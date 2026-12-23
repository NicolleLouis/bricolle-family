import base64
import gzip
import json
from decimal import Decimal

import pytest

from poe2.models import MassiveMittsPrices
from poe2.services.massive_mitts import MassiveMitts
from poe2.services.prices import GuidePrices


pytestmark = pytest.mark.django_db
PATH = "/poe2/craft/massive-mitts/"


@pytest.fixture
def market(monkeypatch):
    quotes = {prefix + "orb of transmutation": {"chaos": price}
              for prefix, price in zip(("", "greater ", "perfect "), ("0.1", "0.2", "2"))}
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: (quotes, False))
    return quotes


@pytest.mark.parametrize("level, totals", [
    (75, [137505, 57902, 19601]),
    (80, [140205, 60602, 19401]), (81, [141455, 61852, 20401]), (85, [144455, 64852, 23401]),
])
def test_pool_and_profit(admin_user, market, level, totals):
    MassiveMittsPrices.objects.create(owner=admin_user, item_level=level, base=1, sale=300)
    result = MassiveMitts.calculate(GuidePrices(), admin_user)
    assert [row["total"] for row in result["rows"] if not row["augmentation"]] == totals
    assert result["best"]["quality"] == "Perfect"
    assert result["rows"][0]["profit"] < 0
    assert result["best"]["threshold"] == Decimal(3 * totals[2]) / 250


def test_save_and_update(admin_client, admin_user, market):
    assert PATH in admin_client.get("/poe2/craft/").content.decode()
    assert "Missing prices" in admin_client.get(PATH).content.decode()
    market["divine orb"] = {"chaos": "29.08896"}
    data = dict(item_level=80, base=1, sale=10, base_currency="chaos", sale_currency="divine")
    page = admin_client.post(PATH, data, follow=True)
    assert "Break-even" in page.content.decode()
    saved = MassiveMittsPrices.objects.get(owner=admin_user).updated_at
    assert "Last saved" in page.content.decode()
    assert "end_date" not in page.context["form"].fields
    assert admin_client.post(PATH, dict(data, base=-1)).context["form"].errors
    assert MassiveMittsPrices.objects.get().base == 1
    del market["perfect orb of transmutation"]
    page = admin_client.post(PATH, dict(data, sale=1), follow=True)
    assert "Unavailable" in page.content.decode()
    assert not page.context["complete"]
    assert MassiveMittsPrices.objects.get().updated_at > saved


def test_trade_level_filter(admin_client, market):
    data = dict(item_level=75, base=1, sale=300, base_currency="chaos", sale_currency="chaos")
    page = admin_client.post(PATH, data, follow=True)
    assert "Normal bases · ilvl 75+" in page.content.decode()
    assert MassiveMittsPrices.objects.get().item_level == 75
    assert "item_level" in admin_client.post(PATH, dict(data, item_level=74)).context["form"].errors


def test_saved_currencies_follow_market_without_changing_save_time(admin_client, market):
    market.update({"exalted orb": {"chaos": "0.5"}, "divine orb": {"chaos": "100"}})
    data = dict(item_level=80, base=2, base_currency="exalted", sale=3, sale_currency="divine")
    page = admin_client.post(PATH, data, follow=True)
    record = MassiveMittsPrices.objects.get()
    assert (record.base, record.base_currency, record.sale, record.sale_currency) == (2, "exalted", 3, "divine")
    assert page.context["rows"][0]["cost"] == Decimal("1.1")
    assert page.context["sale_chaos"] == 300
    market["divine orb"]["chaos"] = "50"
    assert admin_client.get(PATH).context["sale_chaos"] == 150
    del market["exalted orb"]
    page = admin_client.get(PATH)
    assert "Exchange rate unavailable" in page.content.decode()
    assert not page.context["leaders"]
    assert all("profit" not in row for row in page.context["rows"])
    assert MassiveMittsPrices.objects.get().updated_at == record.updated_at


def test_conditional_augmentation(admin_client, admin_user, market):
    MassiveMittsPrices.objects.create(owner=admin_user, base=1, sale=300)
    for prefix, price in zip(("", "greater ", "perfect "), ("0.02", "0.04", "6")):
        market[prefix + "orb of augmentation"] = {"chaos": price}
    page = admin_client.get(PATH)
    rows = page.context["rows"]
    assert page.context["complete"]
    assert len(rows) == 12
    assert page.context["best"]["augmentation"] == "Greater"
    assert page.content.decode().count("Estimated purchase budget") == 1
    assert "Greater Orb of Augmentation" in page.content.decode()
    assert page.context["best"]["batch"]["probability"] > 75
    assert page.context["best"] == page.context["best_roi"]
    assert "Highest percentage return" in page.content.decode()
    for index, total in enumerate((140205, 60602, 19401)):
        direct, *combinations = rows[index * 4:index * 4 + 4]
        for row, suffixes, prefixes, price in zip(
            combinations, (76505, 33902, 13201), (63700, 26700, 6200), (0.02, 0.04, 6)
        ):
            melee = 250 / total + (3000 / total) * (250 / suffixes)
            fish = 4 * 3000 / prefixes > price
            resistance = (3000 / total) * (3000 / suffixes + (3000 / prefixes if fish else 0))
            cost = float(direct["cost"]) + (6000 if fish else 3000) / total * price
            assert row["fish"] == fish
            assert float(row["chance"]) == pytest.approx(100 * melee)
            assert float(row["resistance_chance"]) == pytest.approx(100 * resistance)
            assert float(row["cost"]) == pytest.approx(cost)
            assert float(row["profit"]) == pytest.approx(300 * melee + 4 * resistance - cost)
    del market["greater orb of augmentation"]
    rows = admin_client.get(PATH).context["rows"]
    assert all(("profit" in row) == (row["augmentation"] != "Greater") for row in rows)


def test_distinct_profit_and_return_leaders(admin_client, admin_user, market):
    MassiveMittsPrices.objects.create(owner=admin_user, base="0.1", sale=500)
    page = admin_client.get(PATH)
    profit, performance = page.context["leaders"]
    assert profit["quality"] == "Perfect"
    assert performance["quality"] == "Greater"
    assert profit["profit"] > performance["profit"]
    assert performance["roi"] > profit["roi"]
    assert page.content.decode().count("Estimated purchase budget") == 2
    assert page.content.decode().count(" gold</strong>") == 2
    assert "Highest net profit per attempt" in page.content.decode()
    assert "Highest percentage return" in page.content.decode()


def test_trade_prices_are_whole_numbers(admin_client, market):
    data = dict(item_level=80, base=4, sale=10, base_currency="exalted", sale_currency="divine")
    page = admin_client.post(PATH, data, follow=True)
    for name in ("base", "sale"):
        field = str(page.context["form"][name])
        assert f'value="{data[name]}"' in field
        assert 'step="1"' in field
        invalid = admin_client.post(PATH, {**data, name: "1.5"})
        assert name in invalid.context["form"].errors
    record = MassiveMittsPrices.objects.get()
    assert (record.base, record.sale) == (4, 10)


def test_armour_tier_one_in_both_orders(admin_client, market):
    market["divine orb"] = {"chaos": "25"}
    market["greater orb of augmentation"] = {"chaos": "0.04"}
    data = dict(item_level=80, base=1, sale=300, base_currency="chaos", sale_currency="chaos",
                armour_sale=2, armour_currency="divine")
    page = admin_client.post(PATH, data, follow=True)
    record = MassiveMittsPrices.objects.get()
    assert (record.armour_sale, record.armour_currency) == (2, "divine")
    assert page.context["armour_chaos"] == 50
    direct, _, greater, _ = page.context["rows"][-4:]
    armour = (3000 / 19401) * (1000 / 33902) + (1000 / 19401) * (3000 / 26700)
    assert direct["armour_chance"] == 0
    assert float(greater["armour_chance"]) == pytest.approx(100 * armour)
    assert float(greater["eligible"]) == pytest.approx(100 * 7000 / 19401)
    cost = 3 + 0.04 * 7000 / 19401
    melee = float(greater["chance"]) / 100
    assert float(greater["profit"]) == pytest.approx(300 * melee + 50 * armour + 4 * 3 * armour - cost)
    assert float(greater["threshold"]) == pytest.approx((cost - 62 * armour) / melee)
    assert page.context["best"]["batch"]["simulated"]
    del market["divine orb"]
    assert "profit" not in admin_client.get(PATH).context["rows"][-2]
    page = admin_client.post(PATH, dict(data, armour_sale=""), follow=True)
    assert page.context["rows"][-2]["armour_chance"] == 0


def test_resistance_trigger_tracks_orb_price(admin_client, market):
    market["greater orb of augmentation"] = {"chaos": "0.46"}
    page = admin_client.get(PATH)
    assert not page.context["rows"][2]["fish"]
    assert "Skip T2" in page.content.decode()
    market["greater orb of augmentation"] = {"chaos": "0.44"}
    assert admin_client.get(PATH).context["rows"][2]["fish"]


def test_resistance_price_changes_trigger_and_sale_revenue(admin_client, market):
    market["greater orb of augmentation"] = {"chaos": "0.46"}
    market["exalted orb"] = {"chaos": "0.5"}
    data = dict(item_level=80, base=1, sale=10, base_currency="chaos", sale_currency="chaos",
                resistance_sale=10, resistance_currency="exalted")
    page = admin_client.post(PATH, data, follow=True)
    record = MassiveMittsPrices.objects.get()
    assert (record.resistance_sale, record.resistance_currency) == (10, "exalted")
    assert "T2 Elemental Resistance + premium prefix" in page.content.decode()
    assert '<html lang="en">' in page.content.decode()
    assert "38–43% of Armour also applies to Elemental Damage" in page.content.decode()
    assert "+2 to Level of all Melee Skills" in page.content.decode()
    assert page.context["resistance_chaos"] == 5
    row = page.context["rows"][2]
    assert row["fish"] and row["resistance_sale"] == 5
    revenue = (10 * row["chance"] + 5 * row["resistance_chance"]) / 100
    assert float(row["profit"]) == pytest.approx(float(revenue - row["cost"]))
    market["exalted orb"]["chaos"] = "0.4"
    assert not admin_client.get(PATH).context["rows"][2]["fish"]
    del market["exalted orb"]
    assert "profit" not in admin_client.get(PATH).context["rows"][2]
    page = admin_client.post(PATH, dict(data, resistance_sale=0), follow=True)
    row = page.context["rows"][2]
    assert not row["fish"] and row["resistance_chance"] == 0
    assert "profit" in row


def test_mixed_augmentation_decisions_and_batch(admin_client, admin_user, market):
    from math import ceil

    MassiveMittsPrices.objects.create(owner=admin_user, base=1, sale=500, armour_sale=25)
    for prefix, price in zip(("", "greater ", "perfect "), ("0.02", "0.04", "6")):
        market[prefix + "orb of augmentation"] = {"chaos": price}
    page = admin_client.get(PATH)
    best = page.context["best"]
    assert best["quality"] == best["augmentation"] == best["armour_orb"] == "Perfect"
    assert best["resistance_orb"] == "Greater"
    assert best["profit"] > max(row["profit"] for row in page.context["rows"])
    assert float(best["cost"]) == pytest.approx(3 + (4000 * 6 + 3000 * 0.04) / 19401)
    assert float(best["resistance_chance"]) == pytest.approx(
        100 * 3000 / 19401 * (3000 / 13201 + 3000 / 26700)
    )
    expected = sum(chance * payout for chance, payout in best["events"]) - 3
    assert float(expected) == pytest.approx(float(best["profit"]))
    batch = best["batch"]
    size = batch["size"]
    perfect = ceil(size * 4000 / 19401)
    greater = ceil(size * 3000 / 19401)
    assert batch["quantities"] == {"Perfect": perfect, "Greater": greater}
    assert batch["budget"] == size * 3 + perfect * 6 + greater * Decimal("0.04")
    html = page.content.decode()
    assert "First roll" in html and "Augment · Greater" in html and "Augment · Perfect" in html
    assert "Sell now" in html and "Discard" in html


def test_discard_individual_rolls_when_augmentation_costs_too_much(admin_client, admin_user, market):
    MassiveMittsPrices.objects.create(owner=admin_user, base=1, sale=500, armour_sale=1)
    market["greater orb of augmentation"] = {"chaos": "0.6"}
    best = admin_client.get(PATH).context["best"]
    assert best["augmentation"] == "Greater"
    assert best["armour_orb"] is None
    assert best["resistance_orb"] is None
    assert best["resistance_chance"] > 0
    assert best["armour_chance"] > 0


def test_combo_trade_filters(admin_client, market):
    page = admin_client.get(PATH)
    expected = {
        "armour": {3362812763: (38, 43)},
        "resistance": {3372524247: (36, 40), 4220027924: (36, 40), 1671376347: (36, 40)},
    }
    premium = {3299347043: (140, 159), 3484657501: (160, 190), 1062208444: (92, 100)}
    for name, suffixes in expected.items():
        link = page.context["trades"][name]
        assert f'href="{link}"' in page.content.decode()
        token = link.rsplit("/", 1)[1]
        query = json.loads(gzip.decompress(base64.urlsafe_b64decode(token + "===")))
        assert query["type"] == "Massive Mitts"
        assert query["filters"]["type_filters"]["filters"]["rarity"]["option"] == "magic"
        for group, rolls in zip(query["stats"], (premium, suffixes), strict=True):
            assert group["type"] == "count" and group["value"] == {"min": 1}
            assert group["filters"] == [
                {"id": f"explicit.stat_{identifier}", "value": {"min": low, "max": high}}
                for identifier, (low, high) in rolls.items()
            ]


def test_salvage_prices_and_odds(admin_client, admin_user, market):
    assert "Salvage profit unavailable" in admin_client.get(PATH).content.decode()
    MassiveMittsPrices.objects.create(owner=admin_user, item_level=75, base=1, sale=300)
    market["divine orb"] = {"chaos": "25"}
    market["orb of alchemy"] = {"chaos": "0.1"}
    market["fracturing orb"] = {"chaos": "65"}
    response = admin_client.get(PATH)
    salvage = response.context["salvage"]
    assert "Profitable · +" in response.content.decode()
    assert float(salvage["percent"]) == pytest.approx(0.75632649)
    chance = salvage["percent"] / 100
    assert float(salvage["attempts"]) == pytest.approx(float(4 / chance))
    assert float(salvage["profit"]) == pytest.approx(float(chance * (250 - 65)) - 0.1)
    assert float(salvage["threshold"]) == pytest.approx((260 + 0.1 * 4 / float(chance)) / 25)
    market["fracturing orb"] = {"chaos": "250"}
    assert "Unprofitable" in admin_client.get(PATH).content.decode()


def test_fractured_price_only_changes_optional_step(admin_client, admin_user, market):
    market.update({
        "divine orb": {"chaos": "25"},
        "orb of alchemy": {"chaos": "0.1"},
        "fracturing orb": {"chaos": "65"},
    })
    data = dict(item_level=75, base=1, sale=300, base_currency="chaos", sale_currency="chaos")
    original = admin_client.post(PATH, data, follow=True)
    assert original.context["salvage"]["sale"] == 1000
    data.update(fractured_sale=100, fractured_currency="chaos")
    page = admin_client.post(PATH, data, follow=True)
    record = MassiveMittsPrices.objects.get(owner=admin_user)
    assert (record.fractured_sale, record.fractured_currency) == (100, "chaos")
    assert page.context["salvage"]["profit"] < 0
    assert page.context["rows"] == original.context["rows"]
    html = page.content.decode()
    assert html.index("How are probabilities estimated?") < html.index("3. Optional") < html.index('name="fractured_sale"')
    assert html.index("3. Optional") < html.index('name="rare_sale"')
    assert "H4sIAAAAAAAAA3WQQYr" in html and "H4sIAAAAAAAAAzWNUQr" in html
    data.update(rare_sale=2, rare_currency="divine")
    comparison = admin_client.post(PATH, data, follow=True).context["salvage"]
    assert comparison["recommendation"] == "Sell directly"
    assert comparison["direct_sale"] == 50
    assert float(comparison["direct_profit"]) == pytest.approx(0.27816325)
    data.update(fractured_sale=1000)
    assert admin_client.post(PATH, data, follow=True).context["salvage"]["recommendation"] == "Fracture"
    del market["fracturing orb"]
    assert admin_client.get(PATH).context["salvage"]["direct_profit"] == comparison["direct_profit"]
