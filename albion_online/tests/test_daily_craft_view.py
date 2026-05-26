import re
from datetime import timedelta

import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from albion_online.constants.city import City
from albion_online.constants.object_type import ObjectType
from albion_online.models import DailyCraftDraft
from albion_online.models import Object, ObjectTypeGroup, Price


@pytest.mark.django_db
class TestDailyCraftView:
    @pytest.fixture
    def authenticated_client(self, client):
        user = User.objects.create_user(
            username="albion-online-daily-craft-user",
            password="test-password",
            is_staff=True,
            is_superuser=True,
        )
        client.force_login(user)
        return client

    def test_get_returns_page(self, authenticated_client):
        response = authenticated_client.get(reverse("albion_online:daily_craft"))

        assert response.status_code == 200
        assert b"Daily Craft" in response.content
        assert b'name="resource_count"' in response.content
        assert b'name="rrr"' in response.content
        assert b'name="resource_0_type"' in response.content
        assert b"Fill suggested prices" in response.content
        assert b"Results" in response.content
        assert b"Minimum sale price" in response.content

    def test_post_with_resource_type_prefills_prices_and_saves_them(self, authenticated_client):
        resource_type_group, _created = ObjectTypeGroup.objects.get_or_create(
            code=ObjectType.METALBAR,
            defaults={"name": "Metal Bar"},
        )
        for enchantment in range(5):
            resource_object = Object.objects.create(
                aodp_id=f"TEST_T4_METALBAR_VIEW_{enchantment}",
                type=resource_type_group,
                tier=4,
                enchantment=enchantment,
            )
            Price.objects.create(
                object=resource_object,
                city=City.FORT_STERLING,
                quality=1,
                sell_price_min=100 + (20 * enchantment),
                sell_price_min_date=timezone.now(),
            )

        response = authenticated_client.post(
            reverse("albion_online:daily_craft"),
            data={
                "resource_count": 1,
                "rrr": 0,
                "resource_0_type": "METALBAR",
                "resource_0_quantity": 10,
                "resource_0_price_0": "",
                "resource_0_price_1": "",
                "resource_0_price_2": "",
                "resource_0_price_3": "",
                "resource_0_price_4": "",
            },
        )

        assert response.status_code == 200
        assert DailyCraftDraft.objects.count() == 1
        draft = DailyCraftDraft.objects.get()
        assert draft.payload["resources"][0]["resource_type"] == "METALBAR"
        assert draft.payload["resources"][0]["prices_by_enchantment"]["0"] == 100
        assert draft.payload["resources"][0]["prices_by_enchantment"]["4"] == 180

    def test_post_saves_the_draft_and_returns_calculated_results(self, authenticated_client):
        response = authenticated_client.post(
            reverse("albion_online:daily_craft"),
            data={
                "resource_count": 2,
                "rrr": 0,
                "resource_0_type": "METALBAR",
                "resource_0_quantity": 10,
                "resource_0_price_0": 100,
                "resource_0_price_1": 120,
                "resource_0_price_2": 140,
                "resource_0_price_3": 160,
                "resource_0_price_4": 180,
                "resource_1_type": "CLOTH",
                "resource_1_quantity": 5,
                "resource_1_price_0": 200,
                "resource_1_price_1": 220,
                "resource_1_price_2": 240,
                "resource_1_price_3": 260,
                "resource_1_price_4": 280,
            },
        )

        assert response.status_code == 200
        assert b"2.3k" in response.content
        assert b"2.6k" in response.content
        assert DailyCraftDraft.objects.count() == 1
        draft = DailyCraftDraft.objects.get()
        assert draft.payload["resource_count"] == 2
        assert draft.payload["rrr"] == 0
        assert draft.payload["resources"][0]["resource_type"] == "METALBAR"
        assert draft.payload["resources"][0]["quantity"] == 10
        assert draft.payload["resources"][1]["prices_by_enchantment"]["4"] == 280

    def test_post_rejects_invalid_values_without_saving_a_draft(self, authenticated_client):
        response = authenticated_client.post(
            reverse("albion_online:daily_craft"),
            data={
                "resource_count": 1,
                "rrr": 120,
                "resource_0_type": "METALBAR",
                "resource_0_quantity": -1,
                "resource_0_price_0": 100,
                "resource_0_price_1": 120,
                "resource_0_price_2": 140,
                "resource_0_price_3": 160,
                "resource_0_price_4": 180,
            },
        )

        assert response.status_code == 200
        assert b"Please fix the highlighted inputs." in response.content
        assert b"rrr" in response.content
        assert b"resource_0_quantity" in response.content
        assert DailyCraftDraft.objects.count() == 0

    def test_get_restores_a_recently_saved_draft(self, authenticated_client):
        authenticated_client.post(
            reverse("albion_online:daily_craft"),
            data={
                "resource_count": 1,
                "rrr": 30,
                "resource_0_type": "METALBAR",
                "resource_0_quantity": 16,
                "resource_0_price_0": 100,
                "resource_0_price_1": 120,
                "resource_0_price_2": 140,
                "resource_0_price_3": 160,
                "resource_0_price_4": 180,
            },
        )

        response = authenticated_client.get(reverse("albion_online:daily_craft"))
        response_content = response.content.decode()

        assert response.status_code == 200
        assert re.search(r'name="resource_0_quantity"[^>]*value="16"', response_content)
        assert re.search(r'name="resource_0_price_4"[^>]*value="180"', response_content)
        assert 'name="rrr"' in response_content
        assert 'value="30"' in response_content

    def test_get_purges_and_ignores_expired_draft(self, authenticated_client):
        user = User.objects.get(username="albion-online-daily-craft-user")
        expired_draft = DailyCraftDraft.objects.create(
            user=user,
            payload={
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
            },
        )
        DailyCraftDraft.objects.filter(id=expired_draft.id).update(
            saved_at=timezone.now() - timedelta(hours=3)
        )

        response = authenticated_client.get(reverse("albion_online:daily_craft"))
        response_content = response.content.decode()

        assert response.status_code == 200
        assert DailyCraftDraft.objects.count() == 0
        assert not re.search(r'name="resource_0_quantity"[^>]*value="16"', response_content)
