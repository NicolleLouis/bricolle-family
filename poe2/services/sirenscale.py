from decimal import Decimal
from itertools import product

from django import forms

from poe2.models import SavedGuidePrice, SirenscalePrices


class SirenscaleForm(forms.ModelForm):
    item_level = forms.IntegerField(min_value=80, max_value=100, label="Item level")
    base = forms.IntegerField(min_value=0, label="Normal base")
    resistance = forms.IntegerField(min_value=0, label="Resistance sale")
    critical = forms.IntegerField(min_value=0, label="Critical Hit Chance sale")

    class Meta:
        model = SirenscalePrices
        exclude = ("owner",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name.endswith("_currency"):
                field.choices = SavedGuidePrice.currencies
            field.widget.attrs["class"] = "form-select" if isinstance(field.widget, forms.Select) else "form-control"

        for name in ("base", "resistance", "critical"):
            price = self.initial.get(name)
            if isinstance(price, Decimal) and price == int(price):
                self.initial[name] = int(price)


class SirenscaleGloves:
    # PoE2DB Gloves_int, normal modifiers, 2026-12-24. Sum eligible weights
    # per family at floors 1/44/70, retaining its highest available tier
    # when below the floor. Prefix total and suffix totals at ilvl 80/81/82+.
    weights = {
        "Normal": (63700, (72505, 73755, 76755)),
        "Greater": (26700, (32902, 34152, 37152)),
        "Perfect": (6200, (13201, 14201, 17201)),
    }

    @classmethod
    def calculate(cls, prices, owner, data=None):
        record = SirenscalePrices.objects.filter(owner=owner).first() or SirenscalePrices(owner=owner)
        form = SirenscaleForm(data, instance=record)
        if form.is_valid():
            form.save()
            return {"saved": True}

        market, stale = prices.market("Currency")
        amounts = {}
        if record.pk and not form.is_bound:
            for name in ("base", "resistance", "critical"):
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
        total = Decimal(prefixes + suffixes[index])
        second_prefixes, second_suffixes = cls.weights[second]
        # Three T1 prefixes, three elemental resistances per eligible
        # tier and a single T1 Critical Hit Chance modifier of weight 1.
        resistance_weight = 6000 if level >= 82 else 3000
        augment = (3000 + resistance_weight + 1) / total
        # Prefix first + suffix first, per unit of successful suffix weight.
        critical = 3000 / total / second_suffixes[index] + 1 / total * 3000 / second_prefixes
        resistance = critical * resistance_weight
        transmutation = cls._price(market, first, "transmutation")
        augmentation = cls._price(market, second, "augmentation")
        row = {
            "first": first, "second": second, "augment": augment * 100,
            "critical": critical * 100, "resistance": resistance * 100,
            "success": (critical + resistance) * 100, "attempts": 1 / (critical + resistance),
        }
        if transmutation and augmentation and len(amounts) == 3:
            cost = amounts["base"] + transmutation + augment * augmentation
            revenue = resistance * amounts["resistance"] + critical * amounts["critical"]
            row.update(cost=cost, profit=revenue - cost, roi=100 * (revenue - cost) / cost)
        return row
