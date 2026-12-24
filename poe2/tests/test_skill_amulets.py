import base64
import gzip
import json
import re

import pytest

from poe2.models import SkillAmuletPrices
from poe2.services.prices import GuidePrices

pytestmark = pytest.mark.django_db
PATH = "/poe2/craft/skill-amulets/"


@pytest.fixture
def market(monkeypatch):
    quotes = {"orb of transmutation": {"chaos": "0.1"}, "perfect orb of augmentation": {"chaos": "2"}}
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: (quotes, False))


def test_guide_and_default_odds(admin_client, market):
    assert PATH in admin_client.get("/poe2/craft/").content.decode()
    page = admin_client.get(PATH)
    assert page.context["level"] == 80
    assert len(page.context["rows"]) == 9
    assert page.context["best"] is None
    assert float(page.context["rows"][4]["augment"]) == pytest.approx(810000 / 74604)


@pytest.mark.parametrize("level,total,prefixes,suffixes", [
    (80, 163809, 12400, 12502),
    (81, 164059, 12400, 12502),
    (82, 168859, 13400, 16302),
])
def test_both_orders_and_conditional_cost(admin_client, admin_user, market, level, total, prefixes, suffixes):
    data = dict(item_level=level, base="0.5", sale=100, base_currency="chaos", sale_currency="chaos")
    page = admin_client.post(PATH, data, follow=True)
    assert SkillAmuletPrices.objects.get(owner=admin_user).item_level == level
    best = page.context["best"]
    success = 7700 / total * 400 / suffixes + 400 / total * 7700 / prefixes
    cost = 0.6 + 8100 / total * 2
    assert float(best["success"]) == pytest.approx(success * 100)
    assert float(best["cost"]) == pytest.approx(cost)
    assert float(best["profit"]) == pytest.approx(success * 100 - cost)
    invalid = admin_client.post(PATH, dict(data, item_level=83))
    assert "item_level" in invalid.context["form"].errors
    assert SkillAmuletPrices.objects.get(owner=admin_user).item_level == level


def test_sale_search_matches_targets(admin_client, market):
    html = admin_client.get(PATH).content.decode()
    links = re.findall(r'trade2/search/poe2/[^/]+/([\w-]+)', html)
    assert len(links) == 2
    for link in links:
        search = json.loads(gzip.decompress(base64.urlsafe_b64decode(link + "==")))
        assert [item["id"] for item in search["stats"][2]["filters"]] == [
            "implicit.stat_3917489142", "implicit.stat_3981240776",
        ]
    query = json.loads(gzip.decompress(base64.urlsafe_b64decode(links[-1] + "==")))
    assert query["filters"]["type_filters"]["filters"]["ilvl"] == {"min": 80, "max": 82}
    suffixes, prefixes = query["stats"][-2:]
    assert len(suffixes["filters"]) == 4
    assert all(entry["value"]["min"] == 3 for entry in suffixes["filters"])
    minimums = {entry["id"]: entry["value"]["min"] for entry in prefixes["filters"]}
    assert len(minimums) == 9
    assert minimums["explicit.stat_3489782002"] == 80
    assert minimums["explicit.stat_2482852589"] == 45


FINISH = PATH + "?stage=finish"


@pytest.fixture
def finish_market(monkeypatch):
    quotes = {
        "Currency": {"perfect regal orb": 1, "greater exalted orb": 3, "perfect exalted orb": 5, "divine orb": 20},
        "Ritual": {"omen of sinistral crystallisation": 1, "omen of sanctification": 1, "omen of greater exaltation": 2},
        "Essences": {"essence of the breach": 1}, "Breach": {"necrotic catalyst": 1},
    }
    markets = {key: {name: {"chaos": str(value)} for name, value in items.items()} for key, items in quotes.items()}
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: (markets[category], False))
    return markets


def test_finish_prices_and_batches(admin_client, finish_market):
    page = admin_client.post(FINISH, dict(base=37, hit=100, hit_currency="divine", neutral=0, loss=0), follow=True)
    assert page.request["QUERY_STRING"] == "stage=finish"
    result = page.context
    assert result["materials_cost"] == 63
    assert result["cost"] == 100
    assert float(result["profit"]) == pytest.approx(2000 * 2 / 15 - 100)
    assert result["attempts"] == 10
    assert result["budget"] == 1000
    assert result["profitable_batch"]["size"] == 10
    assert result["profitable_batch"]["chance"] == pytest.approx(100 * (1 - (13/15)**10))
    assert result["batch_profit"] == result["profit"] * 10
    for entry, level in zip(result["entries"], [3, 5, 4, 2], strict=True):
        query = json.loads(gzip.decompress(base64.urlsafe_b64decode(entry["url"].split("/")[-1] + "==")))
        assert query["stats"][-2]["filters"][0]["value"]["min"] == level


def test_neutral_sales_can_cover_cost(admin_client, finish_market):
    finish_market["Ritual"]["omen of greater exaltation"]["chaos"] = "9"
    page = admin_client.post(FINISH, dict(base=36, hit=200, neutral=110, loss=50), follow=True)
    assert page.context["cost"] == 100
    assert page.context["profit"] == 14
    assert page.context["profitable_batch"]["size"] == 1
    assert page.context["profitable_batch"]["chance"] == pytest.approx(100 * 13 / 15)
    page = admin_client.post(FINISH, dict(base=36, hit=100, neutral=100, loss=100), follow=True)
    assert page.context["profitable_batch"] is None
    assert page.context["profit"] == 0
    del finish_market["Breach"]["necrotic catalyst"]
    assert "cost" not in admin_client.get(FINISH).context


def test_profit_target_can_require_more_than_one_hit_target(admin_client, finish_market):
    page = admin_client.post(FINISH, dict(base=37, hit=500, neutral=90, loss=0), follow=True)
    batch = page.context["profitable_batch"]
    assert page.context["attempts"] == 10
    assert batch["size"] == 11
    # Independent enumeration of the 3**11 possible sale sequences.
    assert batch["chance"] == pytest.approx(77.38083722475874)
    assert batch["budget"] == 1100
    assert float(batch["profit"]) == pytest.approx(11 * (1990 / 15 - 100))


def test_finish_displays_divine_results(admin_client, finish_market):
    page = admin_client.post(FINISH, dict(base=37, hit=2000, neutral=0, loss=0), follow=True)
    html = page.content.decode()
    assert "Expected results · Divine Orbs" in html
    assert 'Total per craft<div class="fs-4">5.00</div>' in html
    assert 'Average sale<div class="fs-4">13.33</div>' in html
    assert html.count("<td>50.00</td><td>83.33</td>") == 2
    del finish_market["Currency"]["divine orb"]
    assert "Divine Orb exchange rate unavailable" in admin_client.get(FINISH).content.decode()
