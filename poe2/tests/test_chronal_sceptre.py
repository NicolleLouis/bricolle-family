import base64
import gzip
import json
import re

import pytest


@pytest.mark.django_db
def test_chronal_sceptre_trade_targets(admin_client):
    path = "/poe2/craft/chronal-sceptre/"
    assert path in admin_client.get("/poe2/craft/").content.decode()
    page = admin_client.get(path).content.decode()
    searches = re.findall(r'pathofexile2.com/trade/search/poe2/[^/]+/([^"]+)', page)
    assert len(searches) == 3
    for encoded, thresholds in zip(searches, [(2, 0), (0, 3), (2, 3)]):
        query = json.loads(gzip.decompress(base64.urlsafe_b64decode(encoded + "==")))
        assert query["type"] == "Chronal Sceptre"
        damage, prefixes, suffixes = query["stats"]
        assert damage["filters"][0]["value"]["min"] == 90
        assert [entry["value"]["min"] for entry in prefixes["filters"]] == [56, 3, 25, 25, 20, 16]
        assert (prefixes["value"]["min"], suffixes.get("value", {}).get("min", 0)) == thresholds
        if thresholds[1]:
            assert len(suffixes["filters"]) == 5
            assert all("value" not in entry for entry in suffixes["filters"])


MAGIC = "/poe2/craft/chronal-sceptre/?stage=magic"


@pytest.fixture
def currency_market(monkeypatch):
    from poe2.services.prices import GuidePrices

    quotes = {"divine orb": {"chaos": "100"}}
    for prefix in ("", "greater ", "perfect "):
        quotes[prefix + "orb of transmutation"] = {"chaos": "0.1"}
        quotes[prefix + "orb of augmentation"] = {"chaos": "0.2"}
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: (quotes, False))


def decode_trade(link):
    return json.loads(gzip.decompress(base64.urlsafe_b64decode(link.split("/")[-1] + "==")))


@pytest.mark.django_db
def test_magic_rolls_and_trade_filters(admin_client, currency_market):
    page = admin_client.get(MAGIC)
    assert page.status_code == 200
    assert len(page.context["rows"]) == 9
    assert page.context["best"] is None
    trades = {name: decode_trade(link) for name, link in page.context["trades"].items()}
    assert trades["base"]["filters"]["type_filters"]["filters"]["rarity"]["option"] == "normal"
    assert trades["base"]["stats"] == []
    for tier, bounds in (("one", {"min": 105}), ("two", {"min": 90, "max": 104})):
        damage, = trades["damage_" + tier]["stats"]
        assert damage["filters"][0]["value"] == bounds
        paired, suffix = trades["paired_" + tier]["stats"]
        assert paired == damage
        assert trades["premium_" + tier]["stats"] == [damage, trades["recovery"]["stats"][1]]
        assert len(suffix["filters"]) == 6
        assert {"id": "explicit.stat_770672621"} in suffix["filters"]
    prefixes, suffixes = trades["recovery"]["stats"]
    assert [entry["value"]["min"] for entry in prefixes["filters"]] == [56, 3, 25, 25, 20, 16]
    assert [entry["value"]["min"] for entry in suffixes["filters"]] == [15, 30, 30, 56, 11, 41]
    row = page.context["rows"][2]  # Normal then Perfect
    total = 39604 + 60552
    alternative = 952 + 300 * (2 + 44 / 54 + 35 / 36)
    assert float(row["augment"]) == pytest.approx(100 * (150 + alternative + 24550) / total)
    assert float(row["premium_one"]) == pytest.approx(100 * (50 * 3550 / 9551 + 7350 * 50 / 2201) / total)
    assert float(row["paired_one"]) == pytest.approx(100 * (24550 - 7350) * 50 / 2201 / total)
    assert float(row["damage_one"]) == pytest.approx(100 * 50 / total * (1 - 3550 / 9551))
    assert float(row["recovery"]) == pytest.approx(100 * (alternative * 3550 / 9551 + 7350 * 951 / 2201) / total)
    assert float(row["success"]) == pytest.approx(100 * (150 + 24550 * 150 / 2201) / total)


@pytest.mark.django_db
def test_saved_prices_and_lower_level(admin_client, admin_user, currency_market):
    from poe2.models import ChronalSceptrePrices

    amounts = dict(base="0.5", damage_two=10, paired_two=1, damage_one=100, paired_one=200, recovery=5)
    data = {**amounts, **{name + "_currency": "chaos" for name in amounts}}
    data.update(item_level=80, paired_two_currency="divine", damage_one="", paired_one="")
    page = admin_client.post(MAGIC, data, follow=True)
    assert page.redirect_chain == [(MAGIC, 302)]
    assert ChronalSceptrePrices.objects.get(owner=admin_user).item_level == 80
    assert decode_trade(page.context["trades"]["base"])["filters"]["type_filters"]["filters"]["ilvl"] == {
        "min": 80, "max": 81,
    }
    for row in page.context["rows"]:
        assert row["damage_one"] == row["paired_one"] == row["premium_one"] == 0
        cost = 0.6 + float(row["augment"]) * 0.002
        revenue = float(10 * row["damage_two"] + 100 * (row["paired_two"] + row["premium_two"]) + 5 * row["recovery"]) / 100
        assert float(row["profit"]) == pytest.approx(revenue - cost)
    invalid = admin_client.post(MAGIC, dict(data, item_level=82, recovery=-1))
    assert set(invalid.context["form"].errors) == {"damage_one", "paired_one", "recovery"}


@pytest.mark.django_db
def test_conditional_strategy_and_profitable_batch(admin_client, monkeypatch):
    from poe2.services.prices import GuidePrices

    market = {}
    for prefix, first, second in (("", "0.02", "0.02"), ("greater ", "0.03", "0.03"),
                                  ("perfect ", "1.36", "4.52")):
        market[prefix + "orb of transmutation"] = {"chaos": first}
        market[prefix + "orb of augmentation"] = {"chaos": second}
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: (market, False))
    amounts = dict(base=1, damage_two=5, damage_one=80, paired_two=48, paired_one=291, recovery=1)
    data = {**amounts, **{name + "_currency": "chaos" for name in amounts}, "item_level": 82}
    page = admin_client.post(MAGIC, data, follow=True)
    strategy = page.context["strategy"]
    assert strategy["profit"] > page.context["best"]["profit"]
    assert strategy["first"] == "Greater"
    assert [step["quality"] for step in strategy["steps"]] == ["Normal", "Normal", "Greater", "Perfect", "Perfect"]
    assert float(strategy["steps"][2]["gain"]) == pytest.approx(6350 / 22652 - 0.03)
    assert strategy["profit"] > 0, page.context["amounts"]
    batch = strategy["batch"]
    assert 0 < batch["size"] <= 10000
    assert batch["probability"] > 75
    assert batch["profit"] == batch["size"] * strategy["profit"]
    assert batch["cost"] == batch["size"] * strategy["cost"]
    assert b"75% chance of a profitable batch" in page.content

    page = admin_client.post(MAGIC, dict(data, base=100, recovery=0, paired_one=80, paired_two=5), follow=True)
    strategy = page.context["strategy"]
    assert strategy["profit"] < 0
    assert [step["action"] for step in strategy["steps"][:3]] == ["Sell now", "Sell now", "Discard"]
    assert "batch" not in strategy
    assert b"75% chance of a profitable batch" not in page.content


@pytest.mark.django_db
@pytest.mark.parametrize(("premium", "quality"), [(12, "Normal"), (14, "Greater"), (16, "Perfect")])
def test_suffix_prices_drive_both_roll_orders(admin_client, monkeypatch, premium, quality):
    from poe2.services.prices import GuidePrices

    market = {"divine orb": {"chaos": "24.24"}}
    for prefix, price in (("", "0.01928"), ("greater ", "0.03008"), ("perfect ", "4.518336")):
        market[prefix + "orb of transmutation"] = {"chaos": "0.02"}
        market[prefix + "orb of augmentation"] = {"chaos": price}
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: (market, False))
    amounts = dict(base=100, damage_two=5, damage_one=80, paired_two=2, paired_one=12,
                   premium_one=premium, premium_two=6, recovery=1)
    data = {**amounts, **{name + "_currency": "chaos" for name in amounts}, "item_level": 82}
    for name in ("paired_one", "paired_two", "premium_one", "premium_two"):
        data[name + "_currency"] = "divine"
    page = admin_client.post(MAGIC, data, follow=True)
    steps = page.context["strategy"]["steps"]
    assert steps[0]["quality"] == quality
    strong = next(step for step in steps if "Strong suffix" in step["label"])
    sales = [float(payout + strong["price"]) for chance, payout in strong["events"]]
    assert sales[:2] == pytest.approx([premium * 24.24, 6 * 24.24])
    assert b'name="premium_one"' in page.content
    for row in page.context["rows"]:
        revenue = sum(row[name] * amount for name, amount in page.context["amounts"].items() if name != "base")
        assert float(row["profit"]) == pytest.approx(float(revenue / 100 - row["cost"]))
