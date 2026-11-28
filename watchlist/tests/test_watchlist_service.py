import pytest
from django.core.exceptions import ValidationError

from watchlist.models import Entry
from watchlist.services.watchlist import WatchlistService

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("kind", Entry.Kind.values)
def test_add_trims_title_and_appends(owner, kind):
    first = WatchlistService.add(owner, "Premier", "film")
    second = WatchlistService.add(owner, "  Suivant  ", kind)
    assert second.title == "Suivant"
    assert second.kind == kind
    assert list(WatchlistService.entries(owner)) == [first, second]


@pytest.mark.parametrize("title,kind", [("  ", "film"), ("Titre", "invalid"), ("x" * 251, "book")])
def test_add_rejects_invalid_values(owner, title, kind):
    with pytest.raises(ValidationError):
        WatchlistService.add(owner, title, kind)
    assert not Entry.objects.exists()


def test_entries_are_personal(owner, other_owner):
    own_entry = WatchlistService.add(owner, "Personnel", "film")
    WatchlistService.add(other_owner, "Privé", "book")
    assert list(WatchlistService.entries(owner)) == [own_entry]


def test_move_in_both_directions_and_persist(owner):
    entries = [WatchlistService.add(owner, title, "film") for title in ("A", "B", "C")]
    WatchlistService.move(owner, entries[2].pk, "up")
    assert list(WatchlistService.entries(owner)) == [entries[0], entries[2], entries[1]]
    WatchlistService.move(owner, entries[0].pk, "down")
    assert list(WatchlistService.entries(owner)) == [entries[2], entries[0], entries[1]]


def test_move_at_boundaries_does_nothing(owner):
    first = WatchlistService.add(owner, "A", "film")
    last = WatchlistService.add(owner, "B", "film")
    WatchlistService.move(owner, first.pk, "up")
    WatchlistService.move(owner, last.pk, "down")
    assert list(WatchlistService.entries(owner)) == [first, last]


def test_delete_and_add_then_move_with_position_gaps(owner):
    first, middle, last = [WatchlistService.add(owner, title, "book") for title in ("A", "B", "C")]
    WatchlistService.delete(owner, middle.pk)
    added = WatchlistService.add(owner, "D", "series")
    WatchlistService.move(owner, last.pk, "up")
    assert list(WatchlistService.entries(owner)) == [last, first, added]
    assert not Entry.objects.filter(pk=middle.pk).exists()


def test_single_entry_can_move_and_be_deleted(owner):
    entry = WatchlistService.add(owner, "A", "book")
    WatchlistService.move(owner, entry.pk, "up")
    WatchlistService.move(owner, entry.pk, "down")
    assert list(WatchlistService.entries(owner)) == [entry]
    WatchlistService.delete(owner, entry.pk)
    assert not WatchlistService.entries(owner).exists()


def test_cannot_change_another_users_entries(owner, other_owner):
    entry = WatchlistService.add(other_owner, "Privé", "book")
    with pytest.raises(Entry.DoesNotExist):
        WatchlistService.move(owner, entry.pk, "up")
    with pytest.raises(Entry.DoesNotExist):
        WatchlistService.delete(owner, entry.pk)
    assert Entry.objects.filter(pk=entry.pk).exists()


def test_move_rejects_invalid_direction(owner):
    entry = WatchlistService.add(owner, "A", "film")
    with pytest.raises(ValueError):
        WatchlistService.move(owner, entry.pk, "sideways")
