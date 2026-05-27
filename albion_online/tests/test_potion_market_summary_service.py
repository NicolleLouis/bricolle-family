from datetime import timedelta

import pytest
from django.utils import timezone

from albion_online.constants.city import City
from albion_online.constants.object_type import ObjectType
from albion_online.models import Object, Price, Recipe, RecipeInput
from albion_online.services.potion_market_summary import PotionMarketSummaryService


@pytest.mark.django_db
class TestPotionMarketSummaryService:
    def test_build_rows_uses_fixed_recipe_inputs(self):
        now = timezone.now()
        output_object = Object.objects.get(aodp_id="T6_POTION_HEAL")
        foxglove = Object.objects.get(aodp_id="T6_FOXGLOVE")
        goose_eggs = Object.objects.get(aodp_id="T5_EGG")
        potato_schnaps = Object.objects.get(aodp_id="T6_ALCOHOL")
        recipe = Recipe.objects.get(output=output_object)

        for city, timestamp, price_pairs in [
            (City.FORT_STERLING, now - timedelta(minutes=10), [(1, 100, 120), (2, 110, 130), (3, 120, 140)]),
            (City.BRIDGEWATCH, now - timedelta(minutes=10), [(1, 90, 110), (2, 95, 115), (3, 100, 120)]),
        ]:
            for quality, sell_price_min, buy_price_max in price_pairs:
                Price.objects.create(
                    object=output_object,
                    city=city,
                    quality=quality,
                    sell_price_min=sell_price_min,
                    sell_price_min_date=timestamp,
                    buy_price_max=buy_price_max,
                    buy_price_max_date=timestamp,
                )

        for input_object, base_price in [(foxglove, 4), (goose_eggs, 6), (potato_schnaps, 8)]:
            for quality in (1,):
                Price.objects.create(
                    object=input_object,
                    city=City.FORT_STERLING,
                    quality=quality,
                    sell_price_min=base_price,
                    sell_price_min_date=now - timedelta(minutes=10),
                    buy_price_max=base_price + 1,
                    buy_price_max_date=now - timedelta(minutes=10),
                )
                Price.objects.create(
                    object=input_object,
                    city=City.BRIDGEWATCH,
                    quality=quality,
                    sell_price_min=base_price + 1,
                    sell_price_min_date=now - timedelta(minutes=10),
                    buy_price_max=base_price + 2,
                    buy_price_max_date=now - timedelta(minutes=10),
                )

        rows = PotionMarketSummaryService().build_rows([output_object])
        detail_row = PotionMarketSummaryService().build_detail_row(output_object)

        assert len(rows) == 1
        assert rows[0]["detail_key"] == "healing_potion_t6"
        assert {city_summary.city for city_summary in rows[0]["city_summaries"]} == set(City.values)
        assert {city_detail.city for city_detail in detail_row["city_details"]} == set(City.values)
        assert sorted(recipe_input.quantity for recipe_input in recipe.inputs.all()) == [18, 18, 72]

        fort_sterling_summary = next(
            city_summary for city_summary in rows[0]["city_summaries"] if city_summary.city == City.FORT_STERLING
        )
        assert fort_sterling_summary.sell_price == 550
        assert fort_sterling_summary.craft_cost == 466
        assert fort_sterling_summary.craft_margin == 48
