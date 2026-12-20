from datetime import timedelta
from unittest.mock import patch

import pytest
import requests
from django.utils import timezone

from poe2.models import CraftGuide, CraftStep, FarmingGuide, MarketSnapshot
from poe2.services.prices import GuidePrices


pytestmark = pytest.mark.django_db


@pytest.fixture
def market():
    with patch("poe2.services.prices.requests.get") as fetch:
        fetch.return_value.json.return_value = {
            "core": {"primary": "divine", "rates": {"chaos": 20, "exalted": 200}},
            "items": [{"id": "alch", "name": "Orb of Alchemy"}],
            "lines": [{"id": "alch", "primaryValue": 0.125}],
        }
        yield fetch


def test_guides_share_prices(admin_client, market):
    farm = FarmingGuide.objects.create(title="Maps", description="[[Orb of Alchemy|2]]")
    page = admin_client.get(f"/poe2/farming/{farm.pk}/").content.decode()
    assert "5 Chaos Orb / 50 Exalted Orb / 0.25 Divine Orb" in page
    guide = CraftGuide.objects.create(title="Bow", base="Wood", target="Rare")
    CraftStep.objects.create(
        guide=guide, position=1, instruction="Roll", cost="[[Orb of Alchemy|4|chaos]]"
    )
    assert b"10 Chaos Orb" in admin_client.get("/poe2/craft/").content
    assert market.call_count == 1


def test_refresh_and_fallback(market):
    marker = "[[Chaos Orb|20|divine]]"
    assert "1 Divine Orb" in GuidePrices().render(marker)
    MarketSnapshot.objects.update(fetched_at=timezone.now() - timedelta(hours=1))
    market.side_effect = requests.Timeout
    result = GuidePrices().render(marker)
    assert "1 Divine Orb" in result and "cours ancien" in result
    market.side_effect = None
    market.return_value.json.return_value["core"]["rates"]["chaos"] = 40
    assert "0.5 Divine Orb" in GuidePrices().render(marker)
    assert market.call_count == 3


def test_only_fetch_requested_markets(market):
    prices = GuidePrices()
    assert prices.render("Plain text") == "Plain text"
    market.assert_not_called()
    assert "indisponible" in prices.render("[[Essences:Unknown]]")
    assert market.call_args.kwargs["params"]["type"] == "Essences"
    market.side_effect = requests.Timeout
    assert "indisponible" in prices.render("[[Fragments:Unknown]]")
