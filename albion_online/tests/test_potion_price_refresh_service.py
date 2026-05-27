import pytest

from albion_online.constants.object_type import ObjectType
from albion_online.models import Object
from albion_online.services.potion_price_refresh import PotionPriceRefreshService


@pytest.mark.django_db
class TestPotionPriceRefreshService:
    def test_refresh_prices_fetches_output_and_input_objects(self, monkeypatch):
        output_object = Object.objects.get(aodp_id="T6_POTION_HEAL")
        foxglove = Object.objects.get(aodp_id="T6_FOXGLOVE")
        goose_eggs = Object.objects.get(aodp_id="T5_EGG")
        potato_schnaps = Object.objects.get(aodp_id="T6_ALCOHOL")

        called_groups = []

        class FakeFetcher:
            def fetch_current_prices(self, objects, request_log_source):
                called_groups.append(
                    {
                        "objects": [albion_object.aodp_id for albion_object in objects],
                        "request_log_source": request_log_source,
                    }
                )
                return [object() for _ in objects]

        created_prices = PotionPriceRefreshService(fetcher=FakeFetcher()).refresh_prices()

        assert len(called_groups) == 2
        assert called_groups[0]["request_log_source"] == "potion"
        assert called_groups[1]["request_log_source"] == "potion"
        assert called_groups[0]["objects"] == [output_object.aodp_id]
        assert set(called_groups[1]["objects"]) == {
            foxglove.aodp_id,
            goose_eggs.aodp_id,
            potato_schnaps.aodp_id,
        }
        assert len(created_prices) == 4
