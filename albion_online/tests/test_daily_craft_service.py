from decimal import Decimal

import pytest

from albion_online.services.daily_craft_profitability import DailyCraftProfitabilityService


def _build_resource(quantity, prices_by_enchantment):
    return {
        "quantity": quantity,
        "prices_by_enchantment": prices_by_enchantment,
    }


class TestDailyCraftProfitabilityService:
    def test_build_rows_applies_purchase_tax_rrr_and_sale_fees(self):
        service = DailyCraftProfitabilityService()
        payload = {
            "rrr": 30,
            "resources": [
                _build_resource(
                    10,
                    {
                        "0": 100,
                        "1": 100,
                        "2": 100,
                        "3": 100,
                        "4": 100,
                    },
                )
            ],
        }

        rows = service.build_rows(payload)

        tier_zero = rows[0]
        resource_detail = tier_zero["resource_details"][0]

        assert [row["tier"] for row in rows] == [0, 1, 2, 3, 4]
        assert tier_zero["minimum_sale_price"] == 802
        assert tier_zero["minimum_net_revenue"] == Decimal("749.7")
        assert tier_zero["total_effective_cost"] == Decimal("714")
        assert resource_detail["raw_cost"] == Decimal("1000")
        assert resource_detail["purchase_tax_amount"] == Decimal("20")
        assert resource_detail["gross_purchase_cost"] == Decimal("1020")
        assert resource_detail["resource_return_amount"] == Decimal("306")
        assert resource_detail["effective_cost"] == Decimal("714")

    def test_build_rows_aggregates_multiple_resources_for_each_tier(self):
        service = DailyCraftProfitabilityService()
        payload = {
            "rrr": 0,
            "resources": [
                _build_resource(
                    10,
                    {
                        "0": 100,
                        "1": 120,
                        "2": 140,
                        "3": 160,
                        "4": 180,
                    },
                ),
                _build_resource(
                    5,
                    {
                        "0": 200,
                        "1": 220,
                        "2": 240,
                        "3": 260,
                        "4": 280,
                    },
                ),
            ],
        }

        rows = service.build_rows(payload)

        tier_zero = rows[0]
        tier_one = rows[1]

        assert tier_zero["minimum_sale_price"] == 2291
        assert tier_zero["total_effective_cost"] == Decimal("2040.0000")
        assert tier_one["minimum_sale_price"] == 2635
        assert tier_one["resource_details"][0]["price"] == Decimal("120")
        assert tier_one["resource_details"][1]["price"] == Decimal("220")

    def test_build_rows_marks_tier_unavailable_when_any_price_is_missing(self):
        service = DailyCraftProfitabilityService()
        payload = {
            "rrr": 0,
            "resources": [
                _build_resource(
                    10,
                    {
                        "0": 100,
                        "1": 100,
                        "2": 100,
                        "3": 100,
                        "4": 100,
                    },
                ),
                _build_resource(
                    5,
                    {
                        "0": 200,
                        "1": 200,
                        "2": 200,
                        "4": 200,
                    },
                ),
            ],
        }

        rows = service.build_rows(payload)

        assert rows[0]["is_available"] is True
        assert rows[0]["minimum_sale_price"] == 2291
        assert rows[3]["is_available"] is False
        assert rows[3]["minimum_sale_price"] is None
        assert rows[3]["resource_details"][1]["price"] is None
