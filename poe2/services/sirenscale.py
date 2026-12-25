from django import forms

from poe2.models import SirenscalePrices
from poe2.services.magic_craft import MagicCraft, MagicCraftForm


class SirenscaleForm(MagicCraftForm):
    resistance = forms.IntegerField(min_value=0, label="Resistance sale")
    critical = forms.IntegerField(min_value=0, label="Critical Hit Chance sale")

    class Meta:
        model = SirenscalePrices
        exclude = ("owner",)


class SirenscaleGloves(MagicCraft):
    # PoE2DB Gloves_int, normal modifiers, 2026-12-24. Sum eligible weights
    # per family at floors 1/44/70, retaining its highest available tier
    # when below the floor. Prefix total and suffix totals at ilvl 80/81/82+.
    weights = {
        "Normal": ((63700,) * 3, (72505, 73755, 76755)),
        "Greater": ((26700,) * 3, (32902, 34152, 37152)),
        "Perfect": ((6200,) * 3, (13201, 14201, 17201)),
    }

    form_class = SirenscaleForm
    price_names = ("base", "resistance", "critical")
    outcome_labels = {"resistance": "Resistance", "critical": "Critical Hit Chance"}
    prefix_weight = 3000

    @staticmethod
    def _suffix_targets(level):
        return {"resistance": 6000 if level >= 82 else 3000, "critical": 1}
