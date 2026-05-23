from django import forms
from django.core.exceptions import ValidationError


class DailyCraftForm(forms.Form):
    resource_count = forms.IntegerField(min_value=0)
    rrr = forms.IntegerField(min_value=0, max_value=100)

    ENCHANTMENT_TIERS = range(5)

    def clean(self):
        cleaned_data = super().clean()
        resource_count = cleaned_data.get("resource_count")
        rrr = cleaned_data.get("rrr")
        if resource_count is None or rrr is None:
            return cleaned_data

        resources = []
        has_resource_validation_error = False
        for resource_index in range(resource_count):
            quantity = self._clean_integer_field(
                field_name=f"resource_{resource_index}_quantity",
                raw_value=self.data.get(f"resource_{resource_index}_quantity"),
            )
            if quantity is None:
                has_resource_validation_error = True

            prices_by_enchantment = {}
            for tier in self.ENCHANTMENT_TIERS:
                price = self._clean_integer_field(
                    field_name=f"resource_{resource_index}_price_{tier}",
                    raw_value=self.data.get(f"resource_{resource_index}_price_{tier}"),
                )
                if price is None:
                    has_resource_validation_error = True
                prices_by_enchantment[str(tier)] = price

            resources.append(
                {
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
