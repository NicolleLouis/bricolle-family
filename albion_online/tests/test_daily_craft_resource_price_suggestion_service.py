from datetime import timedelta

import pytest
from django.utils import timezone

from albion_online.constants.city import City
from albion_online.constants.object_type import ObjectType
from albion_online.models import Object, ObjectTypeGroup, Price
from albion_online.services.daily_craft_resource_price_suggestion_service import (
    DailyCraftResourcePriceSuggestionService,
)


@pytest.mark.django_db
class TestDailyCraftResourcePriceSuggestionService:
    def test_build_t4_price_suggestions_by_resource_type_uses_latest_t4_quality_one_prices(self):
        resource_type_group, _created = ObjectTypeGroup.objects.get_or_create(
            code=ObjectType.METALBAR,
            defaults={"name": "Metal Bar"},
        )
        older_timestamp = timezone.now() - timedelta(hours=2)
        newer_timestamp = timezone.now()

        t4_metalbar = Object.objects.create(
            aodp_id="TEST_T4_METALBAR",
            type=resource_type_group,
            tier=4,
            enchantment=0,
        )
        t4_metalbar_enchanted = Object.objects.create(
            aodp_id="TEST_T4_METALBAR@1",
            type=resource_type_group,
            tier=4,
            enchantment=1,
        )

        Price.objects.create(
            object=t4_metalbar,
            city=City.FORT_STERLING,
            quality=1,
            sell_price_min=100,
            sell_price_min_date=older_timestamp,
        )
        Price.objects.create(
            object=t4_metalbar,
            city=City.FORT_STERLING,
            quality=1,
            sell_price_min=120,
            sell_price_min_date=newer_timestamp,
        )
        Price.objects.create(
            object=t4_metalbar_enchanted,
            city=City.FORT_STERLING,
            quality=1,
            sell_price_min=250,
            sell_price_min_date=newer_timestamp,
        )

        suggestions = DailyCraftResourcePriceSuggestionService().build_t4_price_suggestions_by_resource_type()

        assert suggestions[ObjectType.METALBAR] == {
            "0": 120,
            "1": 250,
            "2": None,
            "3": None,
            "4": None,
        }
        assert suggestions[ObjectType.CLOTH]["0"] is None
