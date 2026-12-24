from decimal import Decimal
from itertools import product

from django import forms

from poe2.models import SavedGuidePrice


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
                currency = getattr(record, name + "_currency")
                rate = 1 if currency == "chaos" else market.get(currency + " orb", {}).get("chaos")
                amount = getattr(record, name)
                if rate or not amount:
                    amounts[name] = amount * Decimal(rate or 0)

        level = form.cleaned_data.get("item_level", 80) if form.is_bound else record.item_level
        rows = [cls._estimate(level, first, second, market, amounts)
                for first, second in product(cls.weights, repeat=2)]
        ranked = [row for row in rows if "profit" in row]
        return {
            "saved": False, "form": form, "rows": rows, "stale": stale, "amounts": amounts, "level": level,
            "best": max(ranked, key=lambda row: row["profit"], default=None),
        }

    @staticmethod
    def _price(market, quality, orb):
        prefix = "" if quality == "Normal" else quality.lower() + " "
        value = market.get(prefix + "orb of " + orb, {}).get("chaos")
        return Decimal(value) if value else None

    @classmethod
    def _estimate(cls, level, first, second, market, amounts):
        index = min(level, 82) - 80
        prefixes, suffixes = cls.weights[first]
        total = Decimal(prefixes[index] + suffixes[index])
        second_prefixes, second_suffixes = cls.weights[second]
        targets = cls._suffix_targets(level)
        augment = (cls.prefix_weight + sum(targets.values())) / total
        # The second roll is restricted to the opposite side of the item.
        per_weight = (cls.prefix_weight / total / second_suffixes[index]
                      + 1 / total * cls.prefix_weight / second_prefixes[index])
        chances = {name: per_weight * weight for name, weight in targets.items()}
        success = sum(chances.values())
        row = {
            "first": first, "second": second, "augment": augment * 100,
            "success": success * 100, "attempts": 1 / success,
            **{name: chance * 100 for name, chance in chances.items()},
        }
        transmutation = cls._price(market, first, "transmutation")
        augmentation = cls._price(market, second, "augmentation")
        if transmutation and augmentation and len(amounts) == len(cls.price_names):
            cost = amounts["base"] + transmutation + augment * augmentation
            revenue = sum(chance * amounts[name] for name, chance in chances.items())
            row.update(cost=cost, profit=revenue - cost, roi=100 * (revenue - cost) / cost)
        return row
