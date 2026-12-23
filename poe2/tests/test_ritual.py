from decimal import Decimal
from unittest.mock import patch

import pytest

from poe2.services.prices import GuidePrices
from poe2.services.ritual import RitualBudget


@pytest.fixture
def prices():
    markets = {
        "Fragments": {"an audience with the king": "10", "head of the king": "20", "call of the shadows": "3"},
        "UniqueAccessories": {"ingenuity": "100"},
        "Ritual": {"omen of chance": "100", "omen of bartering": "100"},
        "Idols": {"carved cunning": "6000"},
    }
    prices = GuidePrices()
    for category in ("UniqueJewels", "UniqueWeapons", "UniqueArmours", "LineageSupportGems"):
        prices.markets[category] = ({}, False)
    for category, values in markets.items():
        prices.markets[category] = ({name: {"chaos": price} for name, price in values.items()}, False)
    return prices


def test_six_routes_only_sell_unused_fragments(prices):
    budget = RitualBudget(prices).calculate()
    king, bodach = budget["bosses"]
    assert king["total"] == Decimal("66.5") and king["missing"] == 24
    assert bodach["total"] == 30 and bodach["missing"] == 9
    assert [route["net"] for route in budget["routes"]] == [
        Decimal("86.5"), Decimal("76.5"), Decimal("71.5"), 15, 10, -5,
    ]
    assert budget["best_return"] == 865
    assert budget["routes"][-1]["missing"] == 0


def test_missing_head_and_call_do_not_affect_full_route(prices):
    prices.markets["Fragments"] = ({"an audience with the king": {"chaos": "10"}}, True)
    budget = RitualBudget(prices).calculate()
    assert budget["stale"]
    assert [route["net"] for route in budget["routes"]] == [Decimal("86.5")] + [None] * 5


def test_from_nothing_corrupted_quote():
    data = {
        "core": {"primary": "chaos", "rates": {"exalted": 2, "divine": 0.1}},
        "lines": [{"id": 1, "name": "From Nothing", "corrupted": True, "primaryValue": 40}],
    }
    assert GuidePrices()._convert(data, "UniqueJewels")["from nothing"]["chaos"] == "40"


@pytest.mark.django_db
def test_ritual_comparison(admin_client, prices):
    prices.markets["Ritual"][0]["omen of bartering"]["chaos"] = "10"
    with patch.object(GuidePrices, "market", prices.market):
        page = admin_client.get("/poe2/farming/ritual/").content.decode()
    assert page.count("Defeat The Bodach") == 3
    assert page.count(">Jackpot</span>") == 4
    assert page.count(">Key drop</span>") == 2
    assert "Highest profit" in page and "Highest return" in page
    assert "Partial ranking" in page and "Omen of Recombination" not in page


def test_low_price_drops_still_contribute_to_total(prices):
    prices.markets["Ritual"] = ({
        "omen of chance": {"chaos": "100"},
        "omen of bartering": {"chaos": "10"},
        "omen of gambling": {"chaos": "0.49"},
        "omen of refreshment": {"chaos": "0.50"},
    }, False)
    king, _ = RitualBudget(prices).calculate()["bosses"]
    assert king["total"] == Decimal("33.12125")
    assert king["missing"] == 22
    assert [row["name"] for row in king["rows"][:4]] == [
        "Ingenuity", "Omen of Bartering", "Omen of Chance", "Omen of Refreshment",
    ]
    assert all(row["price"] is None for row in king["rows"][4:])
