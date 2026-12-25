from decimal import Decimal

from django import forms

from poe2.models import ChronalSceptrePrices
from poe2.services.magic_craft import MagicCraft, MagicCraftForm, RollPool, TradeSearch
from poe2.services.sceptre_strategy import SceptreStrategy


class ChronalSceptreForm(MagicCraftForm):
    item_level = forms.TypedChoiceField(choices=((80, "80–81"), (82, "82+")), coerce=int)
    base = forms.DecimalField(min_value=0, max_digits=12, decimal_places=4, label="Normal base")

    class Meta:
        model = ChronalSceptrePrices
        exclude = ("owner",)

        @staticmethod
        def formfield_callback(field, **kwargs):
            if field.get_internal_type() == "DecimalField":
                kwargs["min_value"] = 0
            return field.formfield(**kwargs)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("premium_one_currency", "premium_two_currency"):
            self.fields[name].required = False
        if str(self.data.get("item_level", self.instance.item_level)) == "80":
            for name in ("damage_one", "paired_one"):
                self.fields[name].required = False

    def clean(self):
        cleaned = super().clean()
        for name in ("premium_one_currency", "premium_two_currency"):
            cleaned[name] = cleaned.get(name) or getattr(self.instance, name)
        if cleaned.get("item_level") == 80:
            for name in ("damage_one", "paired_one"):
                cleaned[name] = cleaned.get(name) or 0
        return cleaned


# Trade stat IDs and minimum rolls from the recovery search.
PREFIXES = {3984865854: 56, 2162097452: 3, 2854751904: 25, 849987426: 25, 2347036682: 20, 1574590649: 16}
SUFFIXES = {3850614073: 15, 1250712710: 30, 3057012405: 30, 101878827: 56, 1998951374: 11, 770672621: 41}


class ChronalSceptre(MagicCraft):
    form_class = ChronalSceptreForm
    price_names = ("base", "damage_two", "damage_one", "paired_two", "paired_one", "premium_two", "premium_one", "recovery")
    price_fallbacks = {"premium_one": "paired_one", "premium_two": "paired_two"}
    outcome_labels = {
        "damage_two": "T2 only", "damage_one": "T1 only", "paired_two": "T2 + lower suffix",
        "paired_one": "T1 + lower suffix",
        "premium_two": "T2 + T1/T2 suffix", "premium_one": "T1 + T1/T2 suffix", "recovery": "Recovery",
    }
    recoveries = ("recovery",)

    # PoE2DB Sceptres, normal modifiers. At level 82 add 50 each for Damage and Spirit.
    # Level 80 prefix total, suffix total, useful suffixes (any tier), recovery suffixes.
    weights = {
        "Normal": (39504, 60552, 24550, 7350),
        "Greater": (14702, 22652, 8650, 6350),
        "Perfect": (2101, 9551, 3550, 3550),
    }

    @classmethod
    def calculate(cls, prices, owner, data=None):
        result = super().calculate(prices, owner, data)
        if not result["saved"]:
            links = {level: cls._trade_links(prices.league, level) for level in (80, 82)}
            result["trades"] = links[result["level"]]
            result["level_trades"] = links
            if len(result["amounts"]) == len(cls.price_names):
                market, _ = prices.market("Currency")
                transmutations = {key: cls._price(market, key, "transmutation") for key in cls.weights}
                augmentations = {key: cls._price(market, key, "augmentation") for key in cls.weights}
                if all(transmutations.values()) and all(augmentations.values()):
                    pools = {key: cls._pool(result["level"], key) for key in cls.weights}
                    result["strategy"] = SceptreStrategy(
                        pools, transmutations, augmentations, result["amounts"],
                    ).best()
        return result

    @classmethod
    def _pool(cls, level, quality):
        prefixes, suffixes, useful, strong = cls.weights[quality]
        top = 50 if level >= 82 else 0
        # T1 flat damage x4, Spirit and +4 Minion Skills. T2 Physical misses
        # average 16 on 10/54 rolls, Lightning misses 25 on 1/36 rolls.
        alternative = Decimal(4 * 200 + 100 + top + 1)
        if quality != "Perfect":
            alternative += 1 + 300 * (2 + Decimal(44) / 54 + Decimal(35) / 36)
        return RollPool(
            prefixes + 2 * top, suffixes,
            {"damage_one": top, "damage_two": 100, "alternative": alternative},
            {"strong": strong, "other": useful - strong},
        )

    @staticmethod
    def _outcomes(first, second):
        chances = {"recovery": first.pair(second, "alternative", "strong")}
        for tier in ("one", "two"):
            damage = "damage_" + tier
            chances["paired_" + tier] = first.pair(second, damage, "other")
            chances["premium_" + tier] = first.pair(second, damage, "strong")
            # A damage prefix rolled first still sells after a missed Augmentation.
            miss = second.suffixes - sum(second.suffix_targets.values())
            chances[damage] = first.prefix_targets[damage] / first.total * miss / second.suffixes
        return chances

    @staticmethod
    def _trade_links(league, level):
        search = SceptreSearch(league, level)
        count = search.count
        links = {"base": search([], "normal"), "recovery": search([count(PREFIXES), count(SUFFIXES)])}
        for tier, bounds in (("two", {"min": 90, "max": 104}), ("one", {"min": 105})):
            if tier == "one" and level < 82:
                continue
            damage = {"type": "and", "filters": [{"id": "explicit.stat_1798257884", "value": bounds}]}
            links["damage_" + tier] = search([damage])
            links["premium_" + tier] = search([damage, count(SUFFIXES)])
            links["paired_" + tier] = search([damage, count(SUFFIXES, minimum=False)])
        return links


class SceptreSearch:
    first_prefixes = dict(zip(PREFIXES, (61, 4, 32, 32, 26, 21), strict=True))
    first_suffixes = dict(zip(SUFFIXES, (17, 35, 35, 66, 14, 46), strict=True))

    def __init__(self, league, level=82):
        self.league = league
        self.level = level

    @staticmethod
    def count(modifiers, minimum=True, required=1):
        return {
            "type": "count", "value": {"min": required},
            "filters": [
                {"id": f"explicit.stat_{identifier}", **({"value": {"min": value}} if minimum else {})}
                for identifier, value in modifiers.items()
            ],
        }

    def __call__(self, groups, rarity="magic"):
        filters = {
            "category": {"option": "weapon.sceptre"}, "rarity": {"option": rarity},
            "ilvl": {"min": 82} if self.level >= 82 else {"min": 80, "max": 81},
        }
        return TradeSearch.encode(self.league, {
            "type": "Chronal Sceptre", "status": {"option": "securable"},
            "stats": groups, "filters": {"type_filters": {"filters": filters}},
        })

    def base(self, pure):
        prefixes, suffixes = (self.first_prefixes, self.first_suffixes) if pure else (PREFIXES, SUFFIXES)
        return self([self.count(prefixes), self.count(suffixes)])

    def outcome(self, counts):
        first_prefix, second_prefix, first_suffix, second_suffix = counts
        return self([
            self.count(self.first_prefixes, required=first_prefix),
            self.count(self.first_suffixes, required=first_suffix),
            {"type": "and", "filters": [{"id": "explicit.stat_1798257884", "value": {"min": 75}}]},
            self.count(PREFIXES, required=first_prefix + second_prefix),
            self.count(SUFFIXES, required=first_suffix + second_suffix),
        ], "rare")
