from unittest.mock import Mock, patch

import pytest

from poe2.services.logbook import LogbookBudget


@pytest.fixture
def prices():
    markets = {
        "PrecursorTablets": {"expedition tablet, rare": {"chaos": "3.04"}},
        "Currency": {"orb of alchemy": {"chaos": "0.5"}, "exalted orb": {"chaos": "2"}},
        "Expedition": {"expedition logbook": {"chaos": "15"}},
    }
    return Mock(market=lambda category: (markets[category], False))


@pytest.mark.parametrize("rarity", ["normal", "magic", "rare"])
def test_lowest_price_for_both_variants(prices, rarity):
    tablets, _ = prices.market("PrecursorTablets")
    tablets[f"expedition tablet, {rarity}"] = {"chaos": "2.5"}
    budget = LogbookBudget(prices).calculate()
    assert budget["rarity"] == rarity.title()
    assert budget["cheap"] == 10
    assert budget["six_mods"] == 52.5
    assert budget["logbook"] == 15


def test_missing_quotes():
    prices = Mock()
    prices.market.return_value = ({}, True)
    budget = LogbookBudget(prices).calculate()
    assert budget["stale"] and budget["logbook"] is None
    assert "cheap" not in budget and "six_mods" not in budget


@pytest.mark.django_db
def test_guide(admin_client, prices):
    path = "/poe2/farming/expedition-logbook/"
    assert path in admin_client.get("/poe2/farming/").content.decode()
    with patch("poe2.services.prices.GuidePrices.market", side_effect=prices.market):
        page = admin_client.get(path, {"map_price": "10", "rare": "1"}).content.decode()
    assert "doubles drapeaux" in page and page.count("pathofexile.com/trade2/") == 2
    assert "Calculer" not in page and 'name="map_price"' not in page
    assert "Rare à 3.0 Chaos" in page and "15.0 Chaos" in page
    assert "Prix d’un Expedition Logbook" in page
    assert "Orbes seuls" not in page and "Commence en mode cheap" not in page and "Taux de drop" not in page
    assert "<th>11.1</th>" in page and "<th>54.1</th>" in page


@pytest.mark.django_db
def test_tablet_market_and_cache(prices):
    from decimal import Decimal
    from poe2.services.prices import GuidePrices

    with patch("poe2.services.prices.requests.get") as fetch:
        fetch.return_value.json.return_value = {
            "core": {"primary": "divine", "rates": {"chaos": 20, "exalted": 200}},
            "lines": [
                {"id": index, "name": "Expedition Tablet", "variant": rarity, "primaryValue": value}
                for index, (rarity, value) in enumerate([("Normal", .045), ("Rare", .03), ("Magic", .015)])
            ],
        }
        tablets = GuidePrices().market("PrecursorTablets")
        assert GuidePrices().market("PrecursorTablets") == tablets
        fetch.assert_called_once()
        assert "stash/current/item/overview" in fetch.call_args.args[0]

    market = prices.market
    prices.market = lambda category: tablets if category == "PrecursorTablets" else market(category)
    calculator = LogbookBudget(prices)
    budget = calculator.calculate()
    assert budget["rarity"] == "Magic"
    assert budget["cheap"] == Decimal("5.6")
    assert budget["six_mods"] == Decimal("45.9")
