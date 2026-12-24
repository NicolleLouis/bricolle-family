from decimal import Decimal
from unittest.mock import Mock, patch

import pytest

from poe2.services.prices import GuidePrices
from poe2.services.trialmaster import TrialmasterBudget


@pytest.fixture
def prices():
    market = {name.casefold(): {"chaos": "100"} for _, name, _ in TrialmasterBudget.drops}
    market.update({"victorious fate": {"chaos": "8"}, "deadly fate": {"chaos": "6"},
                   "cowardly fate": {"chaos": "4"}})
    return Mock(market=Mock(return_value=(market, False)))


def test_default_earns_most_expensive_fate(prices):
    result = TrialmasterBudget(prices).calculate({"ultimatum": "10"})
    assert result["selected"] == "Victorious"
    assert result["cost"] == 20
    assert result["total"] == 101
    assert result["net"] == 81
    assert result["return_percent"] == 405


@pytest.mark.parametrize("price", ["", "-1", "NaN", "invalid"])
def test_invalid_price_keeps_partial_gross_only(prices, price):
    del prices.market.return_value[0]["hateforge"]
    result = TrialmasterBudget(prices).calculate({"ultimatum": price})
    assert result["missing"] == 1 and result["total"] == 99
    assert result["net"] is result["cost"] is result["return_percent"] is None


@pytest.mark.django_db
def test_selected_fate_is_excluded_from_purchases(admin_client, prices):
    with patch.object(GuidePrices, "market", prices.market):
        page = admin_client.get("/poe2/farming/the-trialmaster/?fate=Deadly&ultimatum=0.5").content.decode()
    assert "1 × Deadly Fate" not in page
    assert "1 × Victorious Fate" in page and "1 × Cowardly Fate" in page
    assert "88.50 Chaos" in page and "Ixchel" in page


def test_corrupted_adorned_price():
    data = {
        "core": {"primary": "chaos", "rates": {"divine": 1, "exalted": 1}},
        "lines": [{"id": 1, "name": "The Adorned", "corrupted": True, "primaryValue": 40}],
    }
    assert Decimal(GuidePrices()._convert(data, "UniqueJewels")["the adorned"]["chaos"]) == 40


@pytest.mark.parametrize("currency, amount", [("exalted", "50"), ("divine", "0.1"), ("chaos", "10")])
def test_currency_conversion_in_profit(prices, currency, amount):
    prices.market.return_value[0].update({"exalted orb": {"chaos": "0.2"}, "divine orb": {"chaos": "100"}})
    result = TrialmasterBudget(prices).calculate({"ultimatum": amount, "ultimatum_currency": currency})
    assert result["cost"] == 20 and result["net"] == 81 and result["return_percent"] == 405
    assert result["form"]["currency"].value() == currency


@pytest.mark.parametrize("currency", ["divine", "unknown"])
def test_missing_rate_or_invalid_currency_blocks_profit(prices, currency):
    result = TrialmasterBudget(prices).calculate({"ultimatum": "1", "ultimatum_currency": currency})
    assert result["cost"] is result["net"] is None


@pytest.mark.django_db
def test_saved_price_survives_visits_and_changes_only_on_valid_post(admin_client, admin_user, prices):
    from poe2.models import SavedGuidePrice

    path = "/poe2/farming/the-trialmaster/"
    prices.market.return_value[0]["exalted orb"] = {"chaos": "0.5"}
    with patch.object(GuidePrices, "market", prices.market):
        response = admin_client.post(path, {"ultimatum": "3.5", "ultimatum_currency": "exalted", "fate": "Deadly"})
        assert response.url == path + "?fate=Deadly"
        record = SavedGuidePrice.objects.get(owner=admin_user)
        page = admin_client.get(path)
        assert page.context["budget"]["cost"] == Decimal("11.75")
        content = page.content.decode()
        assert "Last saved" in content and 'value="3.5"' in content
        assert content.index("Exalted Orb") < content.index("Chaos Orb") < content.index("Divine Orb")
        assert 'value="exalted" selected' in content
        admin_client.get(path, {"ultimatum": "90"})
        admin_client.post(path, {"ultimatum": "-1"})
        assert SavedGuidePrice.objects.get().updated_at == record.updated_at
        admin_client.post(path, {"ultimatum": "2", "ultimatum_currency": "chaos"})
        assert admin_client.get(path).context["budget"]["cost"] == 12
        record.refresh_from_db()
        assert record.amount == 2 and record.currency == "chaos"
