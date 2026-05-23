from datetime import timedelta

import pytest
from django.utils import timezone

from albion_online.constants.city import City
from albion_online.constants.object_type import ObjectType
from albion_online.models import Object, ObjectTypeGroup, Price, Recipe, RecipeInput
from albion_online.services.mercenary_jacket_market_summary import (
    MercenaryJacketMarketSummaryService,
)


@pytest.mark.django_db
class TestMercenaryJacketMarketSummaryService:
    def test_build_rows_ignores_stale_quality_prices_when_fresh_prices_exist(self):
        now = timezone.now()
        mercenary_jacket = Object.objects.create(
            aodp_id="TEST_T4_ARMOR_LEATHER_SET1_STALE_FRESH",
            name="Adept's Mercenary Jacket",
            type_id=ObjectType.ARMOR,
            tier=4,
            enchantment=2,
            equipment_category="CHEST",
            crafting_tree="leather_chest",
        )
        leather = Object.objects.create(
            aodp_id="TEST_T4_LEATHER_LEVEL1_STALE_FRESH@2",
            name="Adept's Leather",
            type_id=ObjectType.LEATHER,
            tier=4,
            enchantment=2,
            crafting_tree="leather_chest",
        )
        recipe = Recipe.objects.create(output=mercenary_jacket, output_quantity=1)
        RecipeInput.objects.create(recipe=recipe, object=leather, quantity=16)

        for quality, timestamp, sell_price_min, buy_price_max in [
            (1, now - timedelta(days=2), 100, 400),
            (2, now - timedelta(minutes=30), 200, 500),
            (3, now - timedelta(minutes=30), 300, 600),
        ]:
            Price.objects.create(
                object=mercenary_jacket,
                city=City.BRIDGEWATCH,
                quality=quality,
                sell_price_min=sell_price_min,
                sell_price_min_date=timestamp,
                buy_price_max=buy_price_max,
                buy_price_max_date=timestamp,
            )

        service = MercenaryJacketMarketSummaryService()
        rows = service.build_rows([mercenary_jacket])
        detail_row = service.build_detail_row(mercenary_jacket)

        bridgewatch_summary = next(summary for summary in rows[0]["city_summaries"] if summary.city == City.BRIDGEWATCH)
        bridgewatch_detail = next(detail for detail in detail_row["city_details"] if detail.city == City.BRIDGEWATCH)

        assert bridgewatch_summary.sell_price == 250
        assert bridgewatch_summary.sell_price_freshness["class_name"] != "bg-danger"
        assert bridgewatch_summary.is_hidden is False
        assert bridgewatch_detail.sell_price == 250
        assert bridgewatch_detail.is_hidden is False

    def test_build_rows_uses_only_first_quality_for_resource_inputs(self):
        now = timezone.now()
        mercenary_jacket = Object.objects.create(
            aodp_id="TEST_T4_ARMOR_LEATHER_SET1_RESOURCE_ONLY_Q1",
            name="Adept's Mercenary Jacket",
            type_id=ObjectType.ARMOR,
            tier=4,
            enchantment=0,
            equipment_category="CHEST",
            crafting_tree="leather_chest",
        )
        leather = Object.objects.create(
            aodp_id="TEST_T4_LEATHER_RESOURCE_ONLY_Q1",
            name="Worked Leather",
            type_id=ObjectType.LEATHER,
            tier=4,
            enchantment=0,
            crafting_tree="leather_chest",
        )
        recipe = Recipe.objects.create(output=mercenary_jacket, output_quantity=1)
        RecipeInput.objects.create(recipe=recipe, object=leather, quantity=16)

        for quality, timestamp, sell_price_min, buy_price_max in [
            (1, now - timedelta(minutes=30), 5, 9),
            (2, now - timedelta(days=2), 100, 130),
            (3, now - timedelta(days=2), 100, 150),
        ]:
            Price.objects.create(
                object=leather,
                city=City.FORT_STERLING,
                quality=quality,
                sell_price_min=sell_price_min,
                sell_price_min_date=timestamp,
                buy_price_max=buy_price_max,
                buy_price_max_date=timestamp,
            )

        for quality, sell_price_min, buy_price_max in [
            (1, 100, 400),
            (2, 200, 500),
            (3, 300, 600),
            (4, 900, 900),
        ]:
            Price.objects.create(
                object=mercenary_jacket,
                city=City.FORT_STERLING,
                quality=quality,
                sell_price_min=sell_price_min,
                sell_price_min_date=now - timedelta(minutes=30),
                buy_price_max=buy_price_max,
                buy_price_max_date=now - timedelta(minutes=30),
            )

        service = MercenaryJacketMarketSummaryService()
        detail_row = service.build_detail_row(mercenary_jacket)
        fort_sterling_detail = next(detail for detail in detail_row["city_details"] if detail.city == City.FORT_STERLING)

        assert fort_sterling_detail.is_hidden is False
        assert fort_sterling_detail.craft_cost == 69
        assert fort_sterling_detail.input_details[0].sell_price == 5
        assert fort_sterling_detail.input_details[0].sell_price_freshness["label"] == "Info fiable"
        assert fort_sterling_detail.input_details[0].sell_price_age_label == "Dernier prix: il y a 1 heure"
        assert fort_sterling_detail.input_details[0].is_hidden is False

    def test_build_rows_averages_only_qualities_one_to_three_per_city(self):
        now = timezone.now()
        mercenary_jacket = Object.objects.create(
            aodp_id="TEST_T4_ARMOR_LEATHER_SET1_SERVICE",
            name="Adept's Mercenary Jacket",
            type_id=ObjectType.ARMOR,
            tier=4,
            enchantment=2,
            equipment_category="CHEST",
            crafting_tree="leather_chest",
        )
        leather = Object.objects.create(
            aodp_id="TEST_T4_LEATHER_LEVEL1_SERVICE@2",
            name="Adept's Leather",
            type_id=ObjectType.LEATHER,
            tier=4,
            enchantment=2,
            crafting_tree="leather_chest",
        )
        recipe = Recipe.objects.create(output=mercenary_jacket, output_quantity=1)
        RecipeInput.objects.create(recipe=recipe, object=leather, quantity=16)

        Price.objects.create(
            object=mercenary_jacket,
            city=City.BRIDGEWATCH,
            quality=1,
            sell_price_min=100,
            sell_price_min_date=now - timedelta(minutes=30),
            buy_price_max=400,
            buy_price_max_date=now - timedelta(minutes=30),
        )
        Price.objects.create(
            object=mercenary_jacket,
            city=City.BRIDGEWATCH,
            quality=2,
            sell_price_min=200,
            sell_price_min_date=now - timedelta(minutes=30),
            buy_price_max=500,
            buy_price_max_date=now - timedelta(minutes=30),
        )
        Price.objects.create(
            object=mercenary_jacket,
            city=City.BRIDGEWATCH,
            quality=3,
            sell_price_min=300,
            sell_price_min_date=now - timedelta(minutes=30),
            buy_price_max=600,
            buy_price_max_date=now - timedelta(minutes=30),
        )
        Price.objects.create(
            object=mercenary_jacket,
            city=City.BRIDGEWATCH,
            quality=4,
            sell_price_min=900,
            sell_price_min_date=now - timedelta(minutes=30),
            buy_price_max=900,
            buy_price_max_date=now - timedelta(minutes=30),
        )
        Price.objects.create(
            object=leather,
            city=City.BRIDGEWATCH,
            quality=1,
            sell_price_min=4,
            sell_price_min_date=now - timedelta(minutes=30),
            buy_price_max=8,
            buy_price_max_date=now - timedelta(minutes=30),
        )
        Price.objects.create(
            object=leather,
            city=City.BRIDGEWATCH,
            quality=2,
            sell_price_min=5,
            sell_price_min_date=now - timedelta(minutes=30),
            buy_price_max=9,
            buy_price_max_date=now - timedelta(minutes=30),
        )
        Price.objects.create(
            object=leather,
            city=City.BRIDGEWATCH,
            quality=3,
            sell_price_min=6,
            sell_price_min_date=now - timedelta(minutes=30),
            buy_price_max=10,
            buy_price_max_date=now - timedelta(minutes=30),
        )
        Price.objects.create(
            object=mercenary_jacket,
            city=City.CAERLEON,
            quality=1,
            sell_price_min=1000,
            sell_price_min_date=now - timedelta(hours=2),
            buy_price_max=1300,
            buy_price_max_date=now - timedelta(hours=2),
        )
        Price.objects.create(
            object=mercenary_jacket,
            city=City.CAERLEON,
            quality=2,
            sell_price_min=1100,
            sell_price_min_date=now - timedelta(hours=2),
            buy_price_max=1400,
            buy_price_max_date=now - timedelta(hours=2),
        )
        Price.objects.create(
            object=mercenary_jacket,
            city=City.CAERLEON,
            quality=3,
            sell_price_min=1200,
            sell_price_min_date=now - timedelta(hours=2),
            buy_price_max=1500,
            buy_price_max_date=now - timedelta(hours=2),
        )
        Price.objects.create(
            object=leather,
            city=City.CAERLEON,
            quality=1,
            sell_price_min=100,
            sell_price_min_date=now - timedelta(hours=2),
            buy_price_max=130,
            buy_price_max_date=now - timedelta(hours=2),
        )
        Price.objects.create(
            object=leather,
            city=City.CAERLEON,
            quality=2,
            sell_price_min=100,
            sell_price_min_date=now - timedelta(hours=2),
            buy_price_max=140,
            buy_price_max_date=now - timedelta(hours=2),
        )
        Price.objects.create(
            object=leather,
            city=City.CAERLEON,
            quality=3,
            sell_price_min=100,
            sell_price_min_date=now - timedelta(hours=2),
            buy_price_max=150,
            buy_price_max_date=now - timedelta(hours=2),
        )
        Price.objects.create(
            object=mercenary_jacket,
            city=City.MARTLOCK,
            quality=1,
            sell_price_min=2000,
            sell_price_min_date=now - timedelta(days=2),
            buy_price_max=2300,
            buy_price_max_date=now - timedelta(days=2),
        )
        Price.objects.create(
            object=mercenary_jacket,
            city=City.MARTLOCK,
            quality=2,
            sell_price_min=2100,
            sell_price_min_date=now - timedelta(days=2),
            buy_price_max=2400,
            buy_price_max_date=now - timedelta(days=2),
        )
        Price.objects.create(
            object=mercenary_jacket,
            city=City.MARTLOCK,
            quality=3,
            sell_price_min=2200,
            sell_price_min_date=now - timedelta(days=2),
            buy_price_max=2500,
            buy_price_max_date=now - timedelta(days=2),
        )
        Price.objects.create(
            object=leather,
            city=City.MARTLOCK,
            quality=1,
            sell_price_min=50,
            sell_price_min_date=now - timedelta(days=2),
            buy_price_max=80,
            buy_price_max_date=now - timedelta(days=2),
        )
        Price.objects.create(
            object=leather,
            city=City.MARTLOCK,
            quality=1,
            sell_price_min=50,
            sell_price_min_date=now - timedelta(days=2),
            buy_price_max=90,
            buy_price_max_date=now - timedelta(days=2),
        )
        Price.objects.create(
            object=leather,
            city=City.MARTLOCK,
            quality=3,
            sell_price_min=50,
            sell_price_min_date=now - timedelta(days=2),
            buy_price_max=100,
            buy_price_max_date=now - timedelta(days=2),
        )

        service = MercenaryJacketMarketSummaryService()
        rows = service.build_rows([mercenary_jacket])

        assert len(rows) == 1
        city_summaries = rows[0]["city_summaries"]
        detail_row = service.build_detail_row(mercenary_jacket)

        bridgewatch_summary = next(summary for summary in city_summaries if summary.city == City.BRIDGEWATCH)
        caerleon_summary = next(summary for summary in city_summaries if summary.city == City.CAERLEON)
        martlock_summary = next(summary for summary in city_summaries if summary.city == City.MARTLOCK)
        bridgewatch_detail = next(detail for detail in detail_row["city_details"] if detail.city == City.BRIDGEWATCH)

        assert bridgewatch_summary.sell_price == 200
        assert bridgewatch_summary.craft_cost == 55
        assert bridgewatch_summary.craft_margin == 132
        assert bridgewatch_summary.craft_margin_percent == pytest.approx(240.0)
        assert bridgewatch_summary.craft_margin_class_name == "bg-success"
        assert bridgewatch_summary.sell_price_freshness["label"] == "Info fiable"
        assert bridgewatch_detail.raw_input_cost == 64
        assert bridgewatch_detail.resource_return_amount == 10
        assert bridgewatch_detail.buy_tax_amount == 1
        assert bridgewatch_detail.sale_fee_amount == 13
        assert bridgewatch_detail.net_sell_price == 187
        assert bridgewatch_detail.sell_price_age_label == "Dernier prix: il y a 1 heure"
        assert bridgewatch_detail.input_details[0].label == "Leather 4.2"
        assert bridgewatch_detail.input_details[0].quantity == 16
        assert bridgewatch_detail.input_details[0].raw_cost == 64
        assert bridgewatch_detail.input_details[0].resource_return_rate == pytest.approx(0.153)
        assert bridgewatch_detail.input_details[0].resource_return_amount == 10
        assert bridgewatch_detail.input_details[0].sell_price == 4
        assert bridgewatch_detail.input_details[0].sell_price_age_label == "Dernier prix: il y a 1 heure"
        assert bridgewatch_detail.input_details[0].total_cost == 54
        assert [quality_detail.label for quality_detail in bridgewatch_detail.quality_details] == [
            "Normal",
            "Good",
            "Outstanding",
            "Excellent",
            "Masterpiece",
        ]
        assert bridgewatch_detail.quality_details[0].sell_price_age_label == "Dernier prix: il y a 1 heure"
        assert caerleon_summary.sell_price == 1100
        assert caerleon_summary.craft_cost == 1382
        assert caerleon_summary.craft_margin == -354
        assert caerleon_summary.craft_margin_percent == pytest.approx(-25.615050651230103)
        assert caerleon_summary.craft_margin_class_name == "bg-danger"
        assert caerleon_summary.sell_price_freshness["label"] == "Info > 1 heure"
        assert martlock_summary.is_hidden is True
        assert martlock_summary.sell_price == 2100
        assert martlock_summary.craft_cost is None
        assert martlock_summary.craft_margin is None
        assert martlock_summary.craft_margin_class_name is None
        assert martlock_summary.sell_price_freshness["label"] == "Info > 1 jour"
        martlock_detail = next(detail for detail in detail_row["city_details"] if detail.city == City.MARTLOCK)
        assert martlock_detail.is_hidden is True
        assert martlock_detail.craft_cost == 692
        assert martlock_detail.craft_margin == 1272

    def test_build_rows_applies_city_specific_resource_return_rate_from_object_type_group(self):
        now = timezone.now()
        mercenary_jacket = Object.objects.create(
            aodp_id="TEST_T4_ARMOR_LEATHER_SET1_RRR",
            name="Adept's Mercenary Jacket",
            type_id=ObjectType.ARMOR,
            tier=4,
            enchantment=0,
            equipment_category="CHEST",
            crafting_tree="leather_chest",
        )
        mercenary_type = ObjectTypeGroup.objects.get(code=ObjectType.ARMOR)
        mercenary_type.resource_return_rate_city = City.BRIDGEWATCH
        mercenary_type.save(update_fields=["resource_return_rate_city"])
        leather = Object.objects.create(
            aodp_id="TEST_T4_LEATHER_LEVEL1_RRR",
            name="Adept's Leather",
            type_id=ObjectType.LEATHER,
            tier=4,
            enchantment=0,
            crafting_tree="leather_chest",
        )
        recipe = Recipe.objects.create(output=mercenary_jacket, output_quantity=1)
        RecipeInput.objects.create(recipe=recipe, object=leather, quantity=16)

        Price.objects.create(
            object=mercenary_jacket,
            city=City.BRIDGEWATCH,
            quality=1,
            sell_price_min=300,
            sell_price_min_date=now - timedelta(minutes=30),
            buy_price_max=400,
            buy_price_max_date=now - timedelta(minutes=30),
        )
        Price.objects.create(
            object=leather,
            city=City.BRIDGEWATCH,
            quality=1,
            sell_price_min=10,
            sell_price_min_date=now - timedelta(minutes=30),
            buy_price_max=20,
            buy_price_max_date=now - timedelta(minutes=30),
        )

        service = MercenaryJacketMarketSummaryService()
        rows = service.build_rows([mercenary_jacket])

        bridgewatch_summary = next(summary for summary in rows[0]["city_summaries"] if summary.city == City.BRIDGEWATCH)
        bridgewatch_detail = next(
            detail
            for detail in service.build_detail_row(mercenary_jacket)["city_details"]
            if detail.city == City.BRIDGEWATCH
        )

        assert bridgewatch_detail.input_details[0].total_cost == 101
        assert bridgewatch_summary.craft_cost == 103
