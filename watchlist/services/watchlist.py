from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Max

from watchlist.models import Entry


class WatchlistService:
    @staticmethod
    def entries(owner):
        return Entry.objects.filter(owner=owner)

    @classmethod
    @transaction.atomic
    def add(cls, owner, title, kind):
        cls._lock_owner(owner)
        last_position = cls.entries(owner).aggregate(last=Max("position"))["last"]
        entry = Entry(
            owner=owner,
            title=title.strip(),
            kind=kind,
            position=0 if last_position is None else last_position + 1,
        )
        entry.full_clean()
        entry.save()
        return entry

    @classmethod
    @transaction.atomic
    def delete(cls, owner, entry_id):
        cls._lock_owner(owner)
        cls.entries(owner).get(pk=entry_id).delete()

    @classmethod
    @transaction.atomic
    def move(cls, owner, entry_id, direction):
        if direction not in ("up", "down"):
            raise ValueError("Direction invalide")
        cls._lock_owner(owner)
        entries = list(cls.entries(owner))
        entry_index = next(
            (index for index, entry in enumerate(entries) if entry.pk == entry_id),
            None,
        )
        if entry_index is None:
            raise Entry.DoesNotExist
        neighbor_index = entry_index + (-1 if direction == "up" else 1)
        if 0 <= neighbor_index < len(entries):
            entries[entry_index], entries[neighbor_index] = (
                entries[neighbor_index], entries[entry_index]
            )
            for position, entry in enumerate(entries):
                entry.position = position
            Entry.objects.bulk_update(entries, ["position"])

    @staticmethod
    def _lock_owner(owner):
        # Serialize changes even when the owner's list is empty.
        get_user_model().objects.select_for_update().get(pk=owner.pk)
