import base64
import gzip
import json
from dataclasses import dataclass
from decimal import Decimal
from itertools import product
from urllib.parse import quote

from django import forms

from poe2.models import SavedGuidePrice


class TradeSearch:
    @staticmethod
    def encode(league, query):
        payload = gzip.compress(json.dumps(query, separators=(",", ":")).encode(), mtime=0)
        token = base64.urlsafe_b64encode(payload).decode().rstrip("=")
        return f"https://www.pathofexile.com/trade2/search/poe2/{quote(league)}/{token}"


@dataclass(frozen=True)
class RollPool:
    prefixes: int
    suffixes: int
    prefix_targets: dict
    suffix_targets: dict

    @property
    def total(self):
        return Decimal(self.prefixes + self.suffixes)

    @property
    def augment(self):
        return (sum(self.prefix_targets.values()) + sum(self.suffix_targets.values())) / self.total

    def pair(self, second, prefix, suffix):
        # Transmutation can hit either side. Augmentation must hit the other.
        return (
            self.prefix_targets[prefix] / self.total * second.suffix_targets[suffix] / second.suffixes
            + self.suffix_targets[suffix] / self.total * second.prefix_targets[prefix] / second.prefixes
        )


class MagicCraftForm(forms.ModelForm):
    item_level = forms.IntegerField(min_value=80, max_value=100, label="Item level")
    base = forms.IntegerField(min_value=0, label="Normal base")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name.endswith("_currency"):
                field.choices = SavedGuidePrice.currencies
            field.widget.attrs["class"] = "form-select" if isinstance(field.widget, forms.Select) else "form-control"

        for name in self.fields:
            price = self.initial.get(name)
            if isinstance(price, Decimal) and price == int(price):
                self.initial[name] = int(price)


class MagicCraft:
    recoveries = ()
    price_fallbacks = {}
    outcome_labels = {}

    @classmethod
    def calculate(cls, prices, owner, data=None):
        model = cls.form_class.Meta.model
        record = model.objects.filter(owner=owner).first() or model(owner=owner)
        form = cls.form_class(data, instance=record)
        if form.is_valid():
            form.save()
            return {"saved": True}

        market, stale = prices.market("Currency")
        amounts = {}
        if record.pk and not form.is_bound:
            for name in cls.price_names:
                source = cls.price_fallbacks[name] if getattr(record, name) is None else name
                currency = getattr(record, source + "_currency")
                rate = 1 if currency == "chaos" else market.get(currency + " orb", {}).get("chaos")
                amount = getattr(record, source)
                if rate or not amount:
                    amounts[name] = amount * Decimal(rate or 0)

        level = form.cleaned_data.get("item_level", 80) if form.is_bound else record.item_level
        rows = [cls._estimate(level, first, second, market, amounts)
                for first, second in product(cls.weights, repeat=2)]
        ranked = [row for row in rows if "profit" in row]
        return {
            "saved": False, "form": form, "rows": rows, "stale": stale, "amounts": amounts, "level": level,
            "outcome_labels": list(cls.outcome_labels.values()),
            "best": max(ranked, key=lambda row: row["profit"], default=None),
        }

    @staticmethod
    def _price(market, quality, orb):
        prefix = "" if quality == "Normal" else quality.lower() + " "
        value = market.get(prefix + "orb of " + orb, {}).get("chaos")
        return Decimal(value) if value else None

    @classmethod
    def _pool(cls, level, quality):
        index = min(level, 82) - 80
        prefixes, suffixes = cls.weights[quality]
        return RollPool(prefixes[index], suffixes[index], {"target": cls.prefix_weight}, cls._suffix_targets(level))

    @staticmethod
    def _outcomes(first, second):
        return {name: first.pair(second, "target", name) for name in first.suffix_targets}

    @classmethod
    def _estimate(cls, level, first, second, market, amounts):
        initial = cls._pool(level, first)
        chances = cls._outcomes(initial, cls._pool(level, second))
        augment = initial.augment
        success = sum(chance for name, chance in chances.items() if name not in cls.recoveries)
        row = {
            "first": first, "second": second, "augment": augment * 100,
            "success": success * 100, "attempts": 1 / success,
            **{name: chance * 100 for name, chance in chances.items()},
        }
        row["outcome_rates"] = [row[name] for name in cls.outcome_labels]
        transmutation = cls._price(market, first, "transmutation")
        augmentation = cls._price(market, second, "augmentation")
        if transmutation and augmentation and len(amounts) == len(cls.price_names):
            cost = amounts["base"] + transmutation + augment * augmentation
            revenue = sum(chance * amounts[name] for name, chance in chances.items())
            row.update(cost=cost, profit=revenue - cost, roi=100 * (revenue - cost) / cost)
        return row
