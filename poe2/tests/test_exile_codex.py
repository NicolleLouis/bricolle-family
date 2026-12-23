import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_exile_codex_links(admin_client):
    site = "https://exile.codex-wiki.com/"
    guide = site + "guides/poe2-1-0-how-im-farming-over-500k-gold-per-map-unstable/"
    references = admin_client.get(reverse("poe2:home")).content.decode()
    assert f'href="{site}"' in references
    assert guide in references
    assert guide in admin_client.get(reverse("poe2:farming")).content.decode()
    assert guide not in admin_client.get(reverse("poe2:craft")).content.decode()
