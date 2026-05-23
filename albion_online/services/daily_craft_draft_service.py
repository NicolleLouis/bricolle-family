from datetime import timedelta

from django.utils import timezone

from albion_online.models import DailyCraftDraft


class DailyCraftDraftService:
    RETENTION_WINDOW = timedelta(hours=2)

    def get_current_draft(self, user):
        self.purge_expired()
        return DailyCraftDraft.objects.filter(user=user).first()

    def save_current_draft(self, user, payload):
        draft, _created = DailyCraftDraft.objects.update_or_create(
            user=user,
            defaults={"payload": payload},
        )
        return draft

    def purge_expired(self, current_time=None) -> int:
        reference_time = current_time or timezone.now()
        cutoff = reference_time - self.RETENTION_WINDOW
        deleted_count, _ = DailyCraftDraft.objects.filter(saved_at__lt=cutoff).delete()
        return deleted_count
