from decimal import Decimal
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from poe2.models import MarketSnapshot
from poe2.services.essence_reroll import EssenceReroll
from poe2.services.prices import GuidePrices


def test_rank_profit_and_break_even(monkeypatch):
    monkeypatch.setattr(EssenceReroll, "outcome_weights", {"ice": 1, "flames": 1})
    prices = GuidePrices()
    prices.markets["Essences"] = ({
        "greater essence of ice": {"chaos": "1"},
        "greater essence of flames": {"chaos": "11"},
        "perfect essence of flames": {"chaos": "2"},
        "perfect essence of ice": {"chaos": "10"},
        "essence of hysteria": {"chaos": "500"},
    }, False)
    result = EssenceReroll.calculate(prices)
    (_, reroll), (_, sell) = result["sections"]
    assert len(reroll) == 1
    assert reroll[0]["name"] == "Greater Essence of Ice"
    assert reroll[0]["gain"] == 3
    assert reroll[0]["yield_percent"] == 100
    assert len(sell) == 3
    assert sell[-1]["name"] == "Perfect Essence of Flames"
    assert sell[-1]["gain"] == 0


@pytest.mark.django_db
def test_shared_essence_snapshot_and_separate_ranks(admin_client):
    path = "/poe2/craft/essence-reroll/"
    assert path in admin_client.get("/poe2/craft/").content.decode()
    with patch("poe2.services.prices.requests.get") as fetch:
        fetch.return_value.json.return_value = {
            "core": {"primary": "chaos", "rates": {"divine": 0.01, "exalted": 2}},
            "items": [{"id": "a", "name": "Greater Essence of Ice"},
                      {"id": "b", "name": "Perfect Essence of Ice"}],
            "lines": [{"id": "a", "primaryValue": 1}, {"id": "b", "primaryValue": 9}],
        }
        admin_client.get("/poe2/craft/hysteria-boots/")
        page = admin_client.get(path, {"pool": "mixed"})
        assert [group["expected"] for group in page.context["averages"]] == [Decimal(579) / 9998, Decimal(5211) / 9998]
        assert "mixed" not in page.content.decode()
        assert "Greater Essence of Ice" in page.content.decode()
        assert fetch.call_count == 1
        MarketSnapshot.objects.update(fetched_at=timezone.now() - timedelta(minutes=61))
        fetch.side_effect = ValueError
        assert "last saved prices" in admin_client.get(path).content.decode()
        assert fetch.call_count == 2


@pytest.mark.django_db
def test_filters_and_colors_use_unrounded_quotes(admin_client, monkeypatch):
    quotes = {
        "ice": "0.2", "flames": "0.15", "haste": "0.1", "battle": "0.201",
        "ruin": "0.499", "command": "0.5", "sorcery": "5.8",
    }
    monkeypatch.setattr(EssenceReroll, "outcome_weights", dict.fromkeys(quotes, 1))
    market = {f"greater essence of {name}": {"chaos": price} for name, price in quotes.items()}
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: (market, False))
    page = admin_client.get("/poe2/craft/essence-reroll/")
    assert page.context["averages"][0]["count"] == 7
    (_, reroll), (_, sell) = page.context["sections"]
    assert [row["yield_percent"] for row in reroll] == [200, 100, 50]
    assert [row["name"] for row in sell] == ["Greater Essence of Sorcery", "Greater Essence of Command"]
    html = page.content.decode()
    for color, name in [("success", "Haste"), ("primary", "Flames"), ("warning", "Ice")]:
        assert f"Greater Essence of {name}" in html.split(f'table-{color}">')[1].split("</tr>")[0]
    assert "5.8" in html or "5,8" in html


@pytest.mark.django_db
def test_sale_colors_by_unit_price(admin_client, monkeypatch):
    quotes = {"ice": "0.5", "flames": "1", "battle": "2", "ruin": "2.1"}
    market = {f"greater essence of {name}": {"chaos": price} for name, price in quotes.items()}
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: (market, False))
    html = admin_client.get("/poe2/craft/essence-reroll/").content.decode()
    for name, color in zip(("Ice", "Flames", "Battle", "Ruin"), ("warning", "primary", "primary", "success")):
        row = html.split(f"Greater Essence of {name}</th>")[0].rsplit("<tr", 1)[1]
        assert f"table-{color}" in row


@pytest.mark.django_db
def test_only_reroll_purchases_use_exalted(admin_client, monkeypatch):
    monkeypatch.setattr(EssenceReroll, "outcome_weights", {"ice": 1, "flames": 1})
    market = {
        "exalted orb": {"chaos": "0.0249"},
        "greater essence of ice": {"chaos": "0.031"},
        "greater essence of flames": {"chaos": "0.969"},
    }
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: (market, False))
    page = admin_client.get("/poe2/craft/essence-reroll/")
    html = page.content.decode().replace(",", ".")
    assert "1 chaos = 40.2 exalted" in html
    purchases, sales = html.split("Sell")
    assert "Buy price (exalted)" in purchases
    assert "<td>1.2</td>" in purchases and "<td>3.7</td>" in purchases
    assert "Unit price (chaos)" in sales and "<td>1.0</td>" in sales
    assert str(page.context["sections"][0][1][0]["gain"]) == "0.3915"
    for heading in ("Set of 3", "Average net profit", "Return"):
        assert heading in purchases and heading not in sales
    assert sales.split("</table>")[0].count("<td") == 1


def test_unsold_results_keep_their_probability_and_purchase_cost():
    prices = GuidePrices()
    prices.markets["Essences"] = ({
        "greater essence of ice": {"chaos": "0.499"},
        "greater essence of flames": {"chaos": "0.5"},
        "perfect essence of haste": {"chaos": "0.01"},
    }, False)
    result = EssenceReroll.calculate(prices)
    assert [group["expected"] for group in result["averages"]] == [Decimal(268) / 9998, 0]
    assert result["sections"][0][1] == []


def test_observed_frequencies_exclude_infinite_but_allow_it_as_input():
    prices = GuidePrices()
    market = {}
    for rank in ("greater", "perfect"):
        for outcome, price in {
            "enhancement": "1", "the mind": "2", "the body": "3",
            "opulence": "4", "ruin": "5", "ice": "0.499", "the infinite": "0.01",
        }.items():
            market[f"{rank} essence of {outcome}"] = {"chaos": price}
    prices.markets["Essences"] = (market, False)
    result = EssenceReroll.calculate(prices)
    expected = Decimal(1052 + 944 * 2 + 923 * 3 + 236 * 4 + 193 * 5) / 9998
    assert [group["expected"] for group in result["averages"]] == [expected, expected]
    rerolls = result["sections"][0][1]
    assert len(rerolls) == 2
    for row in rerolls:
        assert row["name"].endswith("of the Infinite")
        assert row["gain"] == expected - Decimal("0.03")
