from django import forms

from poe2.models import SkillAmuletPrices
from poe2.services.magic_craft import MagicCraft, MagicCraftForm


class SkillAmuletForm(MagicCraftForm):
    item_level = forms.TypedChoiceField(choices=[(level, level) for level in range(80, 83)], coerce=int)
    base = forms.DecimalField(min_value=0, max_digits=12, decimal_places=4, label="Normal base")
    sale = forms.DecimalField(min_value=0, max_digits=12, decimal_places=4, label="Magic Amulet sale")

    class Meta:
        model = SkillAmuletPrices
        exclude = ("owner",)


class SkillAmulets(MagicCraft):
    form_class = SkillAmuletForm
    price_names = ("base", "sale")
    # PoE2DB Amulets, normal pool, 2026-12-24. Prefix and suffix totals
    # at item levels 80/81/82, using the same tier floors as Sirenscale.
    weights = {
        "Normal": ((71200, 71200, 72200), (92609, 92859, 96659)),
        "Greater": ((34100, 34100, 35100), (40504, 40754, 44554)),
        "Perfect": ((12400, 12400, 13400), (12502, 12502, 16302)),
    }
    prefix_weight = 7 * 1000 + 300 + 400  # Seven standard T1s, % Life and Spirit.

    @staticmethod
    def _suffix_targets(level):
        return {"sale": 4 * 100}  # Minion, Projectile, Spell and Melee. Exclude Trap.
