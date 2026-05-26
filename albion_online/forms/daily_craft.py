from django import forms
from django.core.exceptions import ValidationError


class DailyCraftForm(forms.Form):
    resource_count = forms.IntegerField(min_value=0)
    rrr = forms.IntegerField(min_value=0, max_value=100)

    ENCHANTMENT_TIERS = range(5)

    def __init__(self, *args, resource_price_suggestions=None, **kwargs):
        self.resource_price_suggestions = resource_price_suggestions or {}
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        resource_count = cleaned_data.get("resource_count")
        rrr = cleaned_data.get("rrr")
        if resource_count is None or rrr is None:
            return cleaned_data

        resources = []
        has_resource_validation_error = False
        for resource_index in range(resource_count):
            resource_type = self.data.get(f"resource_{resource_index}_type") or None
            quantity = self._clean_integer_field(
                field_name=f"resource_{resource_index}_quantity",
                raw_value=self.data.get(f"resource_{resource_index}_quantity"),
            )
            if quantity is None:
                has_resource_validation_error = True

            prices_by_enchantment = {}
            resource_price_suggestions = self.resource_price_suggestions.get(resource_type, {})
            for tier in self.ENCHANTMENT_TIERS:
                raw_price = self.data.get(f"resource_{resource_index}_price_{tier}")
                if raw_price in (None, ""):
                    raw_price = resource_price_suggestions.get(str(tier))
                price = self._clean_integer_field(
                    field_name=f"resource_{resource_index}_price_{tier}",
                    raw_value=raw_price,
                )
                if price is None:
                    has_resource_validation_error = True
                prices_by_enchantment[str(tier)] = price

            resources.append(
                {
                    **({"resource_type": resource_type} if resource_type is not None else {}),
                    "quantity": quantity,
                    "prices_by_enchantment": prices_by_enchantment,
                }
            )

        if has_resource_validation_error:
            return cleaned_data

        cleaned_data["payload"] = {
            "resource_count": resource_count,
            "rrr": rrr,
            "resources": resources,
        }
        return cleaned_data

    def _clean_integer_field(self, field_name: str, raw_value) -> int | None:
        integer_field = forms.IntegerField(min_value=0)
        try:
            return integer_field.clean(raw_value)
        except ValidationError as validation_error:
            self.add_error(None, f"{field_name}: {validation_error.messages[0]}")
            return None
