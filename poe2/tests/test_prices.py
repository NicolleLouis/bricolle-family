from datetime import timedelta
from unittest.mock import patch

import pytest
import requests
from django.utils import timezone

from poe2 import guides
from poe2.models import MarketSnapshot
from poe2.services.expedition import ExpeditionBudget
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


def test_guides_share_prices(admin_client, market, monkeypatch):
    for section, catalog in (("farming", guides.FARMING), ("craft", guides.CRAFT)):
        monkeypatch.setitem(catalog, "example", {"title": "Maps", "summary": "Example"})
        index = admin_client.get(f"/poe2/{section}/").content.decode()
        assert f"/poe2/{section}/example/" in index
    page = admin_client.get("/poe2/farming/example/").content.decode()
    assert "5 Chaos Orb / 50 Exalted Orb / 0.25 Divine Orb" in page
    assert b"10 Chaos Orb" in admin_client.get("/poe2/craft/example/").content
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


def test_grand_expedition(admin_client, market):
    data = market.return_value.json.return_value
    for name, value in (
        ("Expedition Logbook", 0.125),
        ("Perfect Flux", 10.01),
        ("Celestial Alloy", 10),
        ("Void Flux", 0.25),
        ("Chilling Flux", 0.249),
    ):
        data["items"].append({"id": name, "name": name})
        data["lines"].append({"id": name, "primaryValue": value})
    budget = ExpeditionBudget(GuidePrices()).calculate()
    assert budget["total"] == 5
    rows = budget["rows"]
    assert [row["color"] for row in rows[:6]] == [
        "warning", "success", "success", "success", "info", "light"
    ]
    path = "/poe2/farming/grand-expedition/"
    assert path in admin_client.get("/poe2/farming/").content.decode()
    page = admin_client.get(path).content.decode().replace(",", ".")
    assert "5.0 Chaos" in page and "200.0" in page
    assert "Bénéfice net" not in page and "Résultat" not in page
    assert "table-info" in page and "table-danger" not in page
    assert "Perfect Flux" in page and "The Runefather&#x27;s Alloy" in page
    assert len(rows) == 27
    assert page.count(" Saga<") == 4
    assert "Divine Orb (raw drop)" in page and "Rune of Foundations" in page
    assert [call.kwargs["params"]["type"] for call in market.call_args_list] == [
        "Currency", "Expedition", "Verisium", "Ritual", "Runes"
    ]


def test_missing_logbook_does_not_underestimate_cost(market):
    budget = ExpeditionBudget(GuidePrices()).calculate()
    assert budget["total"] is None
    assert all(row["color"] == "light" for row in budget["rows"])
