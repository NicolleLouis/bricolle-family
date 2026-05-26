from albion_online.forms import DailyCraftForm


class TestDailyCraftForm:
    def test_valid_payload_builds_a_normalized_recipe_payload(self):
        form = DailyCraftForm(
            data={
                "resource_count": 1,
                "rrr": 30,
                "resource_0_quantity": 16,
                "resource_0_price_0": 100,
                "resource_0_price_1": 120,
                "resource_0_price_2": 140,
                "resource_0_price_3": 160,
                "resource_0_price_4": 180,
            }
        )

        assert form.is_valid() is True
        assert form.cleaned_data["payload"] == {
            "resource_count": 1,
            "rrr": 30,
            "resources": [
                {
                    "quantity": 16,
                    "prices_by_enchantment": {
                        "0": 100,
                        "1": 120,
                        "2": 140,
                        "3": 160,
                        "4": 180,
                    },
                }
            ],
        }

    def test_empty_resource_fields_are_rejected(self):
        form = DailyCraftForm(
            data={
                "resource_count": 1,
                "rrr": 30,
                "resource_0_quantity": "",
                "resource_0_price_0": "",
                "resource_0_price_1": "",
                "resource_0_price_2": "",
                "resource_0_price_3": "",
                "resource_0_price_4": "",
            }
        )

        assert form.is_valid() is False
        assert "__all__" in form.errors
        assert any("resource_0_quantity" in error for error in form.non_field_errors())
        assert any("resource_0_price_0" in error for error in form.non_field_errors())
        assert any("resource_0_price_4" in error for error in form.non_field_errors())

    def test_negative_values_are_rejected(self):
        form = DailyCraftForm(
            data={
                "resource_count": 1,
                "rrr": 30,
                "resource_0_quantity": -1,
                "resource_0_price_0": 100,
                "resource_0_price_1": -120,
                "resource_0_price_2": 140,
                "resource_0_price_3": 160,
                "resource_0_price_4": 180,
            }
        )

        assert form.is_valid() is False
        assert "__all__" in form.errors
        assert any("resource_0_quantity" in error for error in form.non_field_errors())
        assert any("resource_0_price_1" in error for error in form.non_field_errors())

    def test_invalid_rrr_is_rejected(self):
        form = DailyCraftForm(
            data={
                "resource_count": 1,
                "rrr": 120,
                "resource_0_quantity": 16,
                "resource_0_price_0": 100,
                "resource_0_price_1": 120,
                "resource_0_price_2": 140,
                "resource_0_price_3": 160,
                "resource_0_price_4": 180,
            }
        )

        assert form.is_valid() is False
        assert "rrr" in form.errors

    def test_resource_type_suggestions_fill_missing_price_fields(self):
        form = DailyCraftForm(
            data={
                "resource_count": 1,
                "rrr": 30,
                "resource_0_type": "METALBAR",
                "resource_0_quantity": 16,
                "resource_0_price_0": "",
                "resource_0_price_1": "",
                "resource_0_price_2": "",
                "resource_0_price_3": "",
                "resource_0_price_4": "",
            },
            resource_price_suggestions={
                "METALBAR": {
                    "0": 100,
                    "1": 120,
                    "2": 140,
                    "3": 160,
                    "4": 180,
                }
            },
        )

        assert form.is_valid() is True
        assert form.cleaned_data["payload"] == {
            "resource_count": 1,
            "rrr": 30,
            "resources": [
                {
                    "resource_type": "METALBAR",
                    "quantity": 16,
                    "prices_by_enchantment": {
                        "0": 100,
                        "1": 120,
                        "2": 140,
                        "3": 160,
                        "4": 180,
                    },
                }
            ],
        }
