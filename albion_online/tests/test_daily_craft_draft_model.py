import pytest
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.utils import timezone

from albion_online.models import DailyCraftDraft
from albion_online.models.daily_craft_draft import DailyCraftDraftAdmin


@pytest.mark.django_db
class TestDailyCraftDraftModel:
    def test_create_and_load_daily_craft_draft(self):
        user_model = get_user_model()
        user = user_model.objects.create_user(username="daily-craft-user")

        draft = DailyCraftDraft.objects.create(
            user=user,
            payload={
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
            },
            saved_at=timezone.now(),
        )

        loaded_draft = DailyCraftDraft.objects.get(user=user)

        assert loaded_draft == draft
        assert loaded_draft.payload["resource_count"] == 1
        assert str(loaded_draft) == f"{user} - {loaded_draft.saved_at.isoformat()}"

    def test_model_is_registered_in_admin(self):
        assert isinstance(admin.site._registry[DailyCraftDraft], DailyCraftDraftAdmin)
        assert admin.site._registry[DailyCraftDraft].search_fields == ("user__username", "user__email")
