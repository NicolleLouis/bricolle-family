from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from albion_online.models import DailyCraftDraft
from albion_online.services.daily_craft_draft_service import DailyCraftDraftService


def _build_payload(resource_count=1, rrr=30, quantity=16, price=100):
    return {
        "resource_count": resource_count,
        "rrr": rrr,
        "resources": [
            {
                "quantity": quantity,
                "prices_by_enchantment": {
                    "0": price,
                    "1": price + 20,
                    "2": price + 40,
                    "3": price + 60,
                    "4": price + 80,
                },
            }
        ],
    }


@pytest.mark.django_db
class TestDailyCraftDraftService:
    def test_save_and_load_current_draft(self, monkeypatch):
        user = get_user_model().objects.create_user(username="daily-craft-service-user")
        current_time = timezone.now()
        monkeypatch.setattr("albion_online.services.daily_craft_draft_service.timezone.now", lambda: current_time)
        monkeypatch.setattr("albion_online.models.daily_craft_draft.timezone.now", lambda: current_time)

        payload = _build_payload()
        saved_draft = DailyCraftDraftService().save_current_draft(user, payload)
        loaded_draft = DailyCraftDraftService().get_current_draft(user)

        assert loaded_draft == saved_draft
        assert loaded_draft.payload == payload
        assert loaded_draft.saved_at == current_time

    def test_purge_expired_removes_only_drafts_older_than_two_hours(self):
        user_model = get_user_model()
        recent_user = user_model.objects.create_user(username="daily-craft-recent-user")
        expired_user = user_model.objects.create_user(username="daily-craft-expired-user")
        recent_draft = DailyCraftDraft.objects.create(user=recent_user, payload=_build_payload(price=110))
        expired_draft = DailyCraftDraft.objects.create(user=expired_user, payload=_build_payload(price=130))

        current_time = timezone.now()
        cutoff_time = current_time - timedelta(hours=3)
        DailyCraftDraft.objects.filter(id=expired_draft.id).update(saved_at=cutoff_time)

        deleted_count = DailyCraftDraftService().purge_expired(current_time=current_time)

        assert deleted_count == 1
        assert list(DailyCraftDraft.objects.values_list("id", flat=True)) == [recent_draft.id]

    def test_save_refreshes_the_retention_window(self, monkeypatch):
        user = get_user_model().objects.create_user(username="daily-craft-refresh-user")
        draft = DailyCraftDraft.objects.create(user=user, payload=_build_payload(price=150))
        old_saved_at = timezone.now() - timedelta(hours=3)
        DailyCraftDraft.objects.filter(id=draft.id).update(saved_at=old_saved_at)

        refreshed_time = timezone.now()
        monkeypatch.setattr("albion_online.services.daily_craft_draft_service.timezone.now", lambda: refreshed_time)
        monkeypatch.setattr("albion_online.models.daily_craft_draft.timezone.now", lambda: refreshed_time)

        updated_payload = _build_payload(price=210)
        refreshed_draft = DailyCraftDraftService().save_current_draft(user, updated_payload)

        assert refreshed_draft.saved_at == refreshed_time
        assert refreshed_draft.payload == updated_payload
        assert DailyCraftDraft.objects.get(user=user).saved_at == refreshed_time
