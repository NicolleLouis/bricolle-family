from importlib import import_module
from datetime import timedelta

import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from albion_online.constants.city import City
from albion_online.constants.object_type import ObjectType
from albion_online.models import Object, Price, PriceRefreshJob, Recipe, RecipeInput


@pytest.mark.django_db
class TestPotionView:
    @pytest.fixture
    def authenticated_client(self, client):
        user = User.objects.create_user(
            username="albion-online-potion-user",
            password="test-password",
            is_staff=True,
            is_superuser=True,
        )
        client.force_login(user)
        return client

    def _load_sample_recipe(self):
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

        for input_object in [foxglove, goose_eggs, potato_schnaps]:
            Price.objects.create(
                object=input_object,
                city=City.FORT_STERLING,
                quality=1,
                sell_price_min=4,
                sell_price_min_date=now - timedelta(minutes=10),
                buy_price_max=5,
                buy_price_max_date=now - timedelta(minutes=10),
                )

        return output_object, recipe

    def test_get_returns_page(self, authenticated_client):
        self._load_sample_recipe()

        response = authenticated_client.get(f"{reverse('albion_online:potion')}?city=all")

        assert response.status_code == 200
        assert b"Potion" in response.content
        assert b"Major Healing Potion" in response.content
        assert b"Potion header" in response.content
        assert b"72 Elusive Foxglove" in response.content
        assert b"18 Goose Eggs" in response.content
        assert b"18 Potato Schnaps" in response.content
        assert b"5 Major Healing Potion T6" in response.content
        assert b"Refresh Price" in response.content
        assert b"marketDetailPanel" in response.content
        assert b"data-detail-panel-url" in response.content
        assert b"Fort Sterling" in response.content
        assert b"Bridgewatch" in response.content

    def test_detail_panel_endpoint_returns_fragment(self, authenticated_client):
        self._load_sample_recipe()

        response = authenticated_client.get(
            f"{reverse('albion_online:potion_detail_panel')}?detail_key=healing_potion_t6"
        )

        assert response.status_code == 200
        assert b"data-detail-key=\"healing_potion_t6\"" in response.content
        assert b"Craft cost real" in response.content
        assert b"Resource return" in response.content
        assert b"Sale fee" in response.content

    def test_post_refreshes_prices(self, authenticated_client, monkeypatch):
        potion_view = import_module("albion_online.views.potion")

        called = {"delay": None}

        class FakeDelay:
            def delay(self, **kwargs):
                called["delay"] = kwargs

        monkeypatch.setattr(potion_view, "refresh_price_job", FakeDelay())

        response = authenticated_client.post(f"{reverse('albion_online:potion')}?city=all")

        assert response.status_code == 302
        assert "refresh_job_id=" in response.url
        assert response.url.startswith(f"{reverse('albion_online:potion')}?city=all")
        assert called["delay"] is not None
        job = PriceRefreshJob.objects.get()
        assert job.kind == PriceRefreshJob.Kind.POTION
        assert job.status == PriceRefreshJob.Status.QUEUED

    def test_price_refresh_job_status_returns_json(self, authenticated_client):
        job = PriceRefreshJob.objects.create(
            kind=PriceRefreshJob.Kind.POTION,
            status=PriceRefreshJob.Status.SUCCESS,
            refreshed_count=12,
        )

        response = authenticated_client.get(
            reverse("albion_online:price_refresh_job_status", kwargs={"job_id": job.id})
        )

        assert response.status_code == 200
        assert response.json()["status"] == "success"
        assert response.json()["refreshed_count"] == 12
