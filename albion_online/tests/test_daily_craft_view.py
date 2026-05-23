import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from albion_online.models import DailyCraftDraft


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
        assert b"Results" in response.content
        assert b"Minimum sale price" in response.content

    def test_post_saves_the_draft_and_returns_calculated_results(self, authenticated_client):
        response = authenticated_client.post(
            reverse("albion_online:daily_craft"),
            data={
                "resource_count": 2,
                "rrr": 0,
                "resource_0_quantity": 10,
                "resource_0_price_0": 100,
                "resource_0_price_1": 120,
                "resource_0_price_2": 140,
                "resource_0_price_3": 160,
                "resource_0_price_4": 180,
                "resource_1_quantity": 5,
                "resource_1_price_0": 200,
                "resource_1_price_1": 220,
                "resource_1_price_2": 240,
                "resource_1_price_3": 260,
                "resource_1_price_4": 280,
            },
        )

        assert response.status_code == 200
        assert b"2291" in response.content
        assert b"2635" in response.content
        assert DailyCraftDraft.objects.count() == 1
        draft = DailyCraftDraft.objects.get()
        assert draft.payload["resource_count"] == 2
        assert draft.payload["rrr"] == 0
        assert draft.payload["resources"][0]["quantity"] == 10
        assert draft.payload["resources"][1]["prices_by_enchantment"]["4"] == 280

    def test_post_rejects_invalid_values_without_saving_a_draft(self, authenticated_client):
        response = authenticated_client.post(
            reverse("albion_online:daily_craft"),
            data={
                "resource_count": 1,
                "rrr": 120,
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
