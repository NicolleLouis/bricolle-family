from decimal import Decimal

import pytest

from poe2.services.hysteria import HysteriaBoots
from poe2.services.prices import GuidePrices


@pytest.mark.parametrize("sale, profit", [("1.5", 60), ("0.9", 0), ("0.6", -30)])
def test_expected_profit(sale, profit):
    prices = GuidePrices()
    prices.markets["Essences"] = ({"essence of hysteria": {"chaos": "10.5"}, "divine orb": {"chaos": "100"}}, False)
    result = HysteriaBoots.calculate(prices, {"base": "19.4", "sale": sale})
    assert result["cost"] == Decimal("90")
    assert result["profit"] == Decimal(profit)
    assert result["return_percent"] == Decimal(profit) * 100 / Decimal("90")


@pytest.mark.django_db
def test_manual_quote(admin_client, monkeypatch):
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: ({}, True))
    path = "/poe2/craft/hysteria-boots/"
    assert path in admin_client.get("/poe2/craft/").content.decode()
    page = admin_client.get(path, {"base": 1, "sale": 9, "essence": 1, "rate": 1})
    assert page.context["profit"] == 3
    assert "Average expectation" in page.content.decode()
    assert page.content.count(b"trade2/search") == 2
    invalid = admin_client.get(path, {"base": -1, "sale": 9, "essence": 1, "rate": 1})
    assert "base" in invalid.context["form"].errors


@pytest.mark.django_db
def test_automatic_conversion(admin_client, monkeypatch):
    market = {"essence of hysteria": {"chaos": "9.49"}, "divine orb": {"chaos": "120.25"}}
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: (market, False))
    path = "/poe2/craft/hysteria-boots/"
    assert "Average expectation" not in admin_client.get(path).content.decode()
    page = admin_client.get(path, {"base": "10.5", "sale": "1.5"})
    assert page.context["profit"] == Decimal("120.375")
    html = page.content.decode()
    assert "Average cost" in html and "60 chaos" in html
    assert "Percentage gain" in html and "200.63%" in html
    assert "1 divine =" in html and "120.3 chaos" in html.replace(",", ".")
    assert "rgba(25, 135, 84" in html


@pytest.mark.parametrize("sale, tone", [(0, "danger"), (1, "danger"), (2, None), (3, None), (4, None), (5, "success")])
def test_sale_to_cost_colors(sale, tone):
    prices = GuidePrices()
    prices.markets["Essences"] = ({}, True)
    result = HysteriaBoots.calculate(prices, {"base": 1, "essence": 1, "rate": 3, "sale": sale})
    assert result.get("tone") == tone
