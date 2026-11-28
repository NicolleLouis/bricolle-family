import pytest
from django.test import Client
from django.urls import reverse

from watchlist.models import Entry
from watchlist.services.watchlist import WatchlistService

pytestmark = pytest.mark.django_db


def test_home_is_available_to_regular_users(authenticated_client):
    response = authenticated_client.get(reverse("watchlist:home"))
    assert response.status_code == 200
    assert "Ajoutez un premier" in response.content.decode()
    assert reverse("watchlist:home") in authenticated_client.get(reverse("home")).content.decode()


def test_add_move_delete_workflow(authenticated_client, owner):
    for title, kind in [("Dune", "book"), ("Severance", "series")]:
        response = authenticated_client.post(reverse("watchlist:add"), {"title": title, "kind": kind})
        assert response.status_code == 302
    first, second = WatchlistService.entries(owner)
    authenticated_client.post(reverse("watchlist:move", args=[second.pk]), {"direction": "up"})
    page = authenticated_client.get(reverse("watchlist:home"))
    assert list(page.context["entries"]) == [second, first]
    assert "Série" in page.content.decode()
    response = authenticated_client.post(reverse("watchlist:delete", args=[first.pk]), follow=True)
    assert response.status_code == 200
    assert list(response.context["entries"]) == [second]


@pytest.mark.parametrize("data", [{"title": " ", "kind": "film"}, {"title": "Titre", "kind": "other"}])
def test_invalid_form_keeps_list_and_shows_errors(authenticated_client, owner, data):
    WatchlistService.add(owner, "Déjà présent", "film")
    response = authenticated_client.post(reverse("watchlist:add"), data)
    assert response.status_code == 400
    assert response.context["form"].errors
    assert "Déjà présent" in response.content.decode()
    assert Entry.objects.count() == 1


def test_other_users_entries_are_hidden_and_protected(authenticated_client, other_owner):
    entry = WatchlistService.add(other_owner, "Titre confidentiel", "book")
    assert entry.title not in authenticated_client.get(reverse("watchlist:home")).content.decode()
    assert authenticated_client.post(reverse("watchlist:delete", args=[entry.pk])).status_code == 404
    assert authenticated_client.post(reverse("watchlist:move", args=[entry.pk]), {"direction": "up"}).status_code == 404
    assert Entry.objects.filter(pk=entry.pk).exists()


def test_mutations_require_post_and_valid_direction(authenticated_client, owner):
    entry = WatchlistService.add(owner, "Dune", "film")
    for route, arguments in [("add", []), ("delete", [entry.pk]), ("move", [entry.pk])]:
        assert authenticated_client.get(reverse(f"watchlist:{route}", args=arguments)).status_code == 405
    assert authenticated_client.post(reverse("watchlist:move", args=[entry.pk]), {"direction": "bad"}).status_code == 400


def test_login_required(client):
    response = client.get(reverse("watchlist:home"))
    assert response.status_code == 302
    assert reverse("login") in response.url


def test_post_requires_csrf_token(owner):
    client = Client(enforce_csrf_checks=True)
    client.force_login(owner)
    assert client.post(reverse("watchlist:add"), {"title": "Dune", "kind": "film"}).status_code == 403
