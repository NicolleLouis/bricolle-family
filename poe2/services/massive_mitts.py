import base64
import gzip
import json
from decimal import Decimal
from functools import lru_cache
from itertools import product
from urllib.parse import quote

from django import forms

from poe2.models import SavedGuidePrice, MassiveMittsPrices
from poe2.services.mitts_batch import MittsBatch


# https://poe2db.tw/us/Gloves_str#ModifiersCalc · 2026-12-23
# Normal prefixes and suffixes by family, (required level, estimated weight).
FAMILIES = {
    "Strength": [(1, 1000), (11, 1000), (22, 1000), (33, 1000), (44, 1000), (55, 1000), (66, 1000), (74, 1000)],
    "Dexterity": [(1, 1000), (11, 1000), (22, 1000), (33, 1000), (44, 1000), (55, 1000), (66, 1000), (74, 1000), (81, 1000)],
    "FireResistance": [(1, 1000), (12, 1000), (24, 1000), (36, 1000), (48, 1000), (60, 1000), (71, 1000), (82, 1000)],
    "ColdResistance": [(1, 1000), (14, 1000), (26, 1000), (38, 1000), (50, 1000), (60, 1000), (71, 1000), (82, 1000)],
    "LightningResistance": [(1, 1000), (13, 1000), (25, 1000), (37, 1000), (49, 1000), (60, 1000), (71, 1000), (82, 1000)],
    "ChaosResistance": [(16, 250), (30, 250), (44, 250), (56, 250), (68, 250), (81, 250)],
    "IncreasedLife": [(1, 1000), (6, 1000), (16, 1000), (24, 1000), (33, 1000), (38, 1000), (46, 1000), (54, 1000), (60, 1000)],
    "IncreasedMana": [(1, 1000), (6, 1000), (16, 1000), (25, 1000), (33, 1000), (38, 1000), (46, 1000), (54, 1000), (60, 1000)],
    "BaseLocalDefences": [(1, 1000), (8, 1000), (16, 1000), (25, 1000), (33, 1000), (46, 1000), (54, 1000)],
    "DefencesPercent": [(2, 1000), (16, 1000), (35, 1000), (46, 1000), (54, 1000), (60, 1000), (65, 1000)],
    "BaseLocalDefencesAndLife": [(8, 1000), (16, 1000), (33, 1000), (46, 1000), (60, 1000), (78, 1000)],
    "LocalAttributeRequirements": [(24, 700), (32, 700), (40, 700), (52, 700), (60, 700)],
    "PhysicalDamage": [(1, 1000), (8, 1000), (16, 1000), (33, 1000), (46, 1000), (54, 1000), (60, 800), (65, 600), (75, 400)],
    "FireDamage": [(1, 500), (8, 500), (16, 500), (33, 500), (46, 500), (54, 500), (60, 400), (65, 300), (75, 200)],
    "ColdDamage": [(1, 500), (8, 500), (16, 500), (33, 500), (46, 500), (54, 500), (60, 400), (65, 300), (75, 200)],
    "LightningDamage": [(1, 500), (8, 500), (16, 500), (33, 500), (46, 500), (54, 500), (60, 400), (65, 300), (75, 200)],
    "IncreaseSocketedGemLevel": [(5, 500), (41, 250)],
    "LifeLeech": [(21, 1000), (38, 1000), (54, 1000), (65, 1000)],
    "ManaLeech": [(21, 1000), (38, 1000), (54, 1000), (65, 1000)],
    "LifeGainedFromEnemyDeath": [(1, 750), (11, 750), (22, 750), (33, 750), (44, 750), (55, 750), (66, 750), (77, 750)],
    "ManaGainedFromEnemyDeath": [(1, 750), (12, 750), (23, 750), (34, 750), (45, 750), (56, 750), (67, 750), (78, 750)],
    "LifeGainPerTarget": [(8, 1000), (20, 1000), (30, 1000), (40, 1000)],
    "IncreasedAttackSpeed": [(1, 500), (22, 500), (37, 500), (60, 500)],
    "IncreasedAccuracy": [(1, 800), (11, 800), (18, 800), (26, 800), (36, 800), (48, 800), (58, 800), (67, 400), (76, 200)],
    "CriticalStrikeChanceIncrease": [(5, 1), (20, 1), (30, 1), (44, 1), (58, 1)],
    "ItemFoundRarityIncrease": [(3, 1000), (24, 1000), (40, 1000)],
    "ArmourAppliesToElementalDamage": [(1, 1000), (16, 1000), (36, 1000), (48, 1000), (66, 1000)],
}


class MittsForm(forms.ModelForm):
    base = forms.IntegerField(label="Buy · Normal Massive Mitts", min_value=0, step_size=1)
    sale = forms.IntegerField(label="Sell · +2 to Level of all Melee Skills", min_value=0, step_size=1)
    item_level = forms.IntegerField(label="Base item level (ilvl)", min_value=75, max_value=100)

    class Meta:
        model = MassiveMittsPrices
        fields = ("base", "base_currency", "sale", "sale_currency", "armour_sale", "armour_currency",
                  "resistance_sale", "resistance_currency", "rare_sale", "rare_currency",
                  "fractured_sale", "fractured_currency", "item_level")
        labels = {
            "armour_sale": "Sell · T1 Armour against Elemental Damage + premium prefix",
            "rare_sale": "Sell · Rare +2 to Level of all Melee Skills",
            "fractured_sale": "Sell · Fractured +2 to Level of all Melee Skills",
            "resistance_sale": "Sell · T2 Elemental Resistance + premium prefix",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["armour_currency"].required = False
        for name, field in self.fields.items():
            if name.endswith("_currency"):
                field.choices = SavedGuidePrice.currencies
            field.widget.attrs["class"] = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
        for name in ("rare_sale", "rare_currency", "fractured_sale", "fractured_currency"):
            self.fields[name].widget.attrs["form"] = "mitts-prices"
        for name in ("base", "sale"):
            value = self.initial.get(name)
            if value is not None and value == int(value):
                self.initial[name] = int(value)


    def clean_armour_currency(self):
        return self.cleaned_data["armour_currency"] or "chaos"


class MassiveMitts:
    accepted = {"IncreasedLife", "BaseLocalDefences", "DefencesPercent"}
    prefixes = accepted | {
        "IncreasedMana", "BaseLocalDefencesAndLife", "PhysicalDamage", "FireDamage",
        "ColdDamage", "LightningDamage", "IncreasedAccuracy",
    }
    orbs = {"Normal": 1, "Greater": 44, "Perfect": 70}

    @classmethod
    def calculate(cls, prices, owner, data=None):
        record = MassiveMittsPrices.objects.filter(owner=owner).first() or MassiveMittsPrices(owner=owner)
        if data is not None:
            data = data.copy()
            data.setdefault("resistance_sale", record.resistance_sale)
            data.setdefault("resistance_currency", record.resistance_currency)
            data.setdefault("rare_sale", record.rare_sale if record.rare_sale is not None else "")
            data.setdefault("rare_currency", record.rare_currency)
            data.setdefault("fractured_sale", record.fractured_sale)
            data.setdefault("fractured_currency", record.fractured_currency)
        form = MittsForm(data, instance=record)
        if form.is_valid():
            form.save()
            return {"saved": True}

        market, stale = prices.market("Currency")
        base = sale = None
        armour = Decimal(0)
        if record.pk and not form.is_bound:
            base = cls._in_chaos(record.base, record.base_currency, market)
            sale = cls._in_chaos(record.sale, record.sale_currency, market)
            if record.armour_sale:
                armour = cls._in_chaos(record.armour_sale, record.armour_currency, market)
        resistance = (cls._in_chaos(record.resistance_sale, record.resistance_currency, market)
                      if record.resistance_sale else Decimal(0))
        pools = [cls._pool(record.item_level, quality, minimum, market, resistance)
                 for quality, minimum in cls.orbs.items()]
        # Keep the original single-tier comparisons as a reference.
        rows = []
        candidates = []
        available = [pool for pool in pools if pool["augmentation"]]
        for first in pools:
            for second in [None, *pools]:
                choices = (second, second if armour else None, second if second and second["fish"] else None)
                rows.append(cls._estimate(first, choices, base, sale, armour, resistance))
            options = [None, *available]
            for choices in product(options, options if armour else [None], options if resistance else [None]):
                strategy = cls._estimate(first, choices, base, sale, armour, resistance)
                if strategy.get("profit", 0) > 0:
                    candidates.append(strategy)
        best = max(candidates, key=lambda row: (row["profit"], row["roi"]), default=None)
        best_roi = max(candidates, key=lambda row: (row["roi"], row["profit"]), default=None)
        leaders = [best] if best else []
        if best_roi is not best:
            leaders.append(best_roi)
        for strategy in leaders:
            strategy["batch"] = MittsBatch(strategy, base, sale).plan()
        return {
            "salvage": cls._salvage(record, market),
            "trades": cls._trade_links(prices.league),
            "saved": False, "form": form, "rows": rows, "stale": stale,
            "pools": pools, "armour_chaos": armour, "resistance_chaos": resistance,
            "base_chaos": base, "sale_chaos": sale,
            "best": best, "batch_limit": MittsBatch.limit,
            "best_roi": best_roi, "leaders": leaders,
            "complete": all("profit" in row for row in rows),
        }

    @classmethod
    @lru_cache(maxsize=32)
    def _alchemy_chance(cls, item_level):
        weights = {
            family: sum(weight for level, weight in tiers if level <= item_level)
            for family, tiers in FAMILIES.items()
        }
        melee_family = "IncreaseSocketedGemLevel"
        target = FAMILIES[melee_family][-1][1]

        @lru_cache(maxsize=None)
        def chance(selected):
            prefixes = len(selected & cls.prefixes)
            suffixes = len(selected) - prefixes
            if suffixes == 3:
                return Decimal(0)
            available = weights.keys() - selected
            if prefixes == 3:
                available -= cls.prefixes
            # A +1 roll also blocks the melee family for all remaining draws.
            hits = Decimal(target)
            if len(selected) < 3:
                for family in available - {melee_family}:
                    hits += weights[family] * chance(selected | {family})
            return hits / sum(weights[family] for family in available)

        return chance(frozenset())

    @classmethod
    def _salvage(cls, record, market):
        chance = cls._alchemy_chance(record.item_level)
        sale = cls._in_chaos(record.fractured_sale, record.fractured_currency, market)
        result = {"percent": 100 * chance, "attempts": 4 / chance, "sale": sale}
        alchemy = Decimal(market.get("orb of alchemy", {}).get("chaos") or 0)
        if alchemy <= 0:
            return result
        result["alchemy"] = alchemy
        if record.rare_sale is not None:
            direct = cls._in_chaos(record.rare_sale, record.rare_currency, market)
            result["direct_sale"] = direct
            if direct is not None:
                profit = chance * direct - alchemy
                result.update(direct_profit=profit, direct_roi=100 * profit / alchemy,
                              direct_threshold=alchemy / chance)

        for name in ("fracturing", "divine"):
            price = market.get(name + " orb", {}).get("chaos")
            if sale is None or not price or Decimal(price) <= 0:
                return result
            result[name] = Decimal(price)
        cost = result["alchemy"] + chance * result["fracturing"]
        revenue = chance / 4 * sale
        result.update(
            profit=revenue - cost,
            roi=100 * (revenue - cost) / cost,
            threshold=cost * result["attempts"] / result["divine"],
        )
        if "direct_profit" in result:
            direct_profit = result["direct_profit"]
            if max(direct_profit, result["profit"]) <= 0:
                result["recommendation"] = "Skip recycling"
            elif direct_profit == result["profit"]:
                result["recommendation"] = "Equal expected profit"
            else:
                result["recommendation"] = "Sell directly" if direct_profit > result["profit"] else "Fracture"
        return result

    @staticmethod
    def _trade_links(league):
        # Trade2 explicit stats. Flat and increased Armour must be local to the gloves.
        def any_affix(rolls):
            return {
                "type": "count", "value": {"min": 1},
                "filters": [
                    {"id": f"explicit.stat_{identifier}", "value": {"min": minimum, "max": maximum}}
                    for identifier, minimum, maximum in rolls
                ],
            }

        premium = any_affix([(3299347043, 140, 159), (3484657501, 160, 190), (1062208444, 92, 100)])
        suffixes = {
            "armour": [(3362812763, 38, 43)],
            "resistance": [(3372524247, 36, 40), (4220027924, 36, 40), (1671376347, 36, 40)],
        }
        links = {}
        for name, rolls in suffixes.items():
            query = {
                "status": {"option": "securable"},
                "type": "Massive Mitts",
                "stats": [premium, any_affix(rolls)],
                "filters": {"type_filters": {"filters": {"rarity": {"option": "magic"}}}},
            }
            payload = gzip.compress(json.dumps(query, separators=(",", ":")).encode(), mtime=0)
            token = base64.urlsafe_b64encode(payload).decode().rstrip("=")
            links[name] = f"https://www.pathofexile.com/trade2/search/poe2/{quote(league)}/{token}"
        return links

    @staticmethod
    def _in_chaos(amount, currency, market):
        if currency == "chaos":
            return amount
        rate = market.get(f"{currency} orb", {}).get("chaos")
        return amount * Decimal(rate) if rate else None

    @classmethod
    def _pool(cls, item_level, quality, minimum, market, resistance):
        total = suffixes = accepted = 0
        for family, rolls in FAMILIES.items():
            available = [(level, weight) for level, weight in rolls if level <= item_level]
            # Keep the highest available tier if the minimum would exclude the family.
            threshold = min(minimum, available[-1][0])
            weight = sum(weight for level, weight in available if level >= threshold)
            total += weight
            if family not in cls.prefixes:
                suffixes += weight
            elif family in cls.accepted and rolls[-1][0] <= item_level:
                accepted += rolls[-1][1]

        premium = Decimal(accepted) / (total - suffixes)
        quote_prefix = "" if quality == "Normal" else quality.lower() + " "
        augmentation = market.get(quote_prefix + "orb of augmentation", {}).get("chaos")
        resistance_net = None
        if augmentation and resistance:
            resistance_net = resistance * premium - Decimal(augmentation)
        target = Decimal(FAMILIES["IncreaseSocketedGemLevel"][-1][1])
        return {
            "quality": quality, "total": total, "direct": target / total,
            "target": target, "suffixes": suffixes, "accepted": accepted,
            "premium": premium, "premium_percent": 100 * premium,
            "armour": FAMILIES["ArmourAppliesToElementalDamage"][-1][1],
            "resistance": sum(FAMILIES[element + "Resistance"][-2][1]
                              for element in ("Fire", "Cold", "Lightning")),
            "resistance_net": resistance_net, "fish": bool(resistance_net and resistance_net > 0),
            "transmutation": market.get(quote_prefix + "orb of transmutation", {}).get("chaos"),
            "augmentation": augmentation,
        }

    @staticmethod
    def _estimate(first, choices, base, sale, armour, resistance):
        prefix, armour_orb, resistance_orb = choices
        total = first["total"]
        suffixes = prefix["suffixes"] if prefix else 1
        premium = first["accepted"] if prefix else 0
        melee_weight = first["target"] * (suffixes + premium)
        melee = melee_weight / (total * suffixes)
        # Each event pairs a sale with the cost of the orb actually used.
        events = [(first["direct"], sale or 0)]
        purchases = {}
        weighted_extra = Decimal(0)
        augmented = 0
        combos = {"armour": Decimal(0), "resistance": Decimal(0)}
        values = {"melee": sale, "armour": armour, "resistance": resistance}
        priced = True
        for branch, orb in zip(("accepted", "armour", "resistance"), choices):
            if not orb:
                continue
            if not orb["augmentation"]:
                priced = False
            price = Decimal(orb["augmentation"] or 0)
            weight = first[branch]
            augmented += weight
            weighted_extra += weight * price
            purchase = purchases.setdefault(orb["quality"], {"price": price, "weight": 0})
            purchase["weight"] += weight
            probability = Decimal(weight) / total
            if branch == "accepted":
                outcomes = {"melee": orb["target"] / suffixes}
                for name in combos:
                    if values[name]:
                        outcomes[name] = Decimal(orb[name]) / suffixes
            else:
                outcomes = {branch: orb["premium"]}
            for name, chance in outcomes.items():
                if name in combos:
                    combos[name] += probability * chance
                events.append((probability * chance, (values[name] or 0) - price))
            events.append((probability * (1 - sum(outcomes.values())), -price))

        row = {
            "quality": first["quality"], "price": first["transmutation"], "total": total,
            "augmentation": prefix["quality"] if prefix else None,
            "armour_orb": armour_orb["quality"] if armour_orb else None,
            "resistance_orb": resistance_orb["quality"] if resistance_orb else None,
            "extra_price": prefix["augmentation"] if prefix else None,
            "direct": 100 * first["direct"], "eligible": Decimal(100 * augmented) / total,
            "chance": 100 * melee, "armour_chance": 100 * combos["armour"],
            "resistance_chance": 100 * combos["resistance"], "fish": bool(resistance_orb),
            "attempts": 1 / (melee + sum(combos.values())),
            "purchases": purchases, "events": events,
        }
        if base is None or sale is None or not row["price"] or not priced:
            return row
        if augmented and (armour is None or resistance is None):
            return row
        weighted_cost = (base + Decimal(row["price"])) * total + weighted_extra
        cost = weighted_cost / total
        other_revenue = sum(chance * (values[name] or 0) for name, chance in combos.items())
        threshold = (weighted_cost - other_revenue * total) * suffixes / melee_weight
        profit = (sale - threshold) * melee
        row.update(cost=cost, threshold=max(0, threshold), profit=profit, roi=100 * profit / cost,
                   resistance_sale=resistance)
        return row
