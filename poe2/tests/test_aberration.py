from decimal import Decimal
from unittest.mock import Mock, patch

import pytest

from poe2.services.aberration import AberrationBudget
from poe2.services.prices import GuidePrices


@pytest.fixture
def prices():
    market = {
        "expedition logbook": {"chaos": "3"},
        "olroth's saga": {"chaos": "7"},
        "uhtred's augury": {"chaos": "100"},
        "uhtred's exodus": {"chaos": "20"},
        "shattered triskelion": {"chaos": "1"},
        "venerable starlit ore": {"chaos": "999"},
        "eyes of the runefather": {"chaos": "1"},
        "runemastered eyes of the runefather": {"chaos": "10"},
        "emergent vigour": {"chaos": "100"},
    }
    return Mock(market=Mock(return_value=(market, False)))


def test_partial_return_charges_entry_once(prices):
    budget = AberrationBudget(prices).calculate()
    assert budget["missing"] == 16
    assert [boss["total"] for boss in budget["bosses"]] == [Decimal("4.1"), Decimal("4.4")]
    assert budget["net"] == Decimal("-1.5")
    assert budget["return_percent"] == -15


def test_missing_cost_prevents_net(prices):
    market, _ = prices.market("Ritual")
    del market["olroth's saga"]
    prices.market.return_value = (market, True)
    budget = AberrationBudget(prices).calculate()
    assert budget["stale"] and budget["net"] is None and budget["cost"] is None


@pytest.mark.django_db
def test_unique_prices_by_variant():
    with patch("poe2.services.prices.requests.get") as request:
        request.return_value.json.return_value = {
            "core": {"primary": "divine", "rates": {"chaos": 20, "exalted": 300}},
            "lines": [
                {"id": 1, "name": "Svalinn", "primaryValue": 2},
                {"id": 2, "name": "Svalinn", "primaryValue": 5, "baseType": "Runemastered Shield"},
                {"id": 3, "name": "Svalinn", "primaryValue": 3, "corrupted": True},
            ],
        }
        market, stale = GuidePrices().market("UniqueArmours")
        assert request.call_args.args[0] == GuidePrices.stash_endpoint
        assert market["runemastered svalinn"]["chaos"] == "100"
        assert not stale and market["svalinn"]["chaos"] == "40"


@pytest.mark.django_db
def test_guide(admin_client, prices):
    path = "/poe2/farming/the-aberration/"
    assert path in admin_client.get("/poe2/farming/").content.decode()
    with patch.object(GuidePrices, "market", prices.market):
        page = admin_client.get(path).content.decode()
    assert page.index("wiki/Olroth,_Origin_of_the_Fall") < page.index("wiki/The_Aberration")
    assert "-1.50 Chaos" in page and "Partial estimate" in page
    assert "-15.0%" in page and "entry cost" not in page
    assert '<html lang="en">' in page and "Farming guides" in page
    assert "start a Grand Expedition" in page and "reforge the Shattered Triskelion" in page
    assert "Shattered Triskelion" not in page.split("<table", 1)[1]
    assert "12.5%" in page and "Expected gross value" in page
    assert "Runemastered Eyes of the Runefather" in page and "&lt;1%" in page


@pytest.mark.django_db
@pytest.mark.parametrize("gross, color", [
    ("9.9", "bg-danger"), ("10", "bg-dark"), ("50", "bg-dark"),
    ("100", "bg-dark"), ("100.1", "bg-success"),
])
def test_profit_gradient(admin_client, gross, color):
    market = {
        "expedition logbook": {"chaos": "3"},
        "olroth's saga": {"chaos": "7"},
        "heroic tragedy": {"chaos": str(Decimal(gross) * 8)},
    }
    with patch.object(GuidePrices, "market", return_value=(market, False)):
        page = admin_client.get("/poe2/farming/the-aberration/").content.decode()
    assert f'bg-gradient text-white rounded h-100 p-3 {color}"' in page
    assert ">Result<" in page and "71 runs" not in page


def test_only_pinnacle_uses_fragment_and_final_boss_only(prices):
    market, _ = prices.market.return_value
    prices.market.side_effect = lambda category: (
        {"the triskelion reforged": {"chaos": "2.2"}} if category == "Fragments" else market,
        category in ("Ritual", "Expedition"),
    )
    budget = AberrationBudget(prices).calculate(only_pinnacle=True)
    assert budget["costs"] == {"The Triskelion Reforged": Decimal("2.2")}
    assert [boss["name"] for boss in budget["bosses"]] == ["The Aberration"]
    assert budget["gross"] == Decimal("4.4")
    assert budget["net"] == Decimal("2.2")
    assert budget["return_percent"] == 100
    assert budget["missing"] == 9 and not budget["stale"]


@pytest.mark.django_db
def test_only_pinnacle_guide_without_fragment_price(admin_client, prices):
    with patch.object(GuidePrices, "market", prices.market):
        page = admin_client.get("/poe2/farming/the-aberration/?mode=only-pinnacle").content.decode()
    assert "1 × The Triskelion Reforged" in page and "Price unavailable" in page
    assert "wiki/The_Aberration" in page and "wiki/Olroth" not in page
    assert "Expedition Logbook" not in page and "Saga" not in page
    assert "Shattered Triskelion" not in page and "Uhtred" not in page
    assert 'href="?mode=full"' in page
