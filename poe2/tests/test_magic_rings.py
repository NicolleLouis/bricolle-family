import base64
import gzip
import json
from unittest.mock import Mock

import pytest

from poe2.services.magic_rings import MagicRings
from poe2.services.prices import GuidePrices


def test_ring_weights_and_level_breakpoints():
    prices = Mock(league="Test")
    prices.market.return_value = ({"perfect orb of augmentation": {"chaos": "3"}}, False)
    result = MagicRings.calculate(prices)
    prices.market.assert_called_once_with("Currency")
    assert result["rates"] == [None] * 7 + ["3"]
    levels = result["levels"]
    assert [pool["weights"] for pool in levels[75]] == [
        [4000, 69500, 4050, 82855],
        [4000, 30500, 4050, 32752],
        [4000, 8400, 4050, 14951],
    ]
    assert levels[78] == levels[75]
    assert levels[79][0]["weights"][-1] == 83855
    assert levels[81][0]["weights"] == [4000, 69500, 4300, 84105]
    assert levels[81][2] == levels[75][2]
    perfect = levels[75][2]
    assert perfect["addPrefix"] == pytest.approx(4000 / 8400)
    assert perfect["suffix"] == pytest.approx(4050 / 23351)


def test_ring_trade_filters():
    prices = Mock(league="Test")
    prices.market.return_value = ({}, True)
    for (_, buy, life, no_life), count in zip(MagicRings.calculate(prices)["bases"], [4, 1, 1], strict=True):
        for link, rarity in [(buy, "normal"), (life, "magic"), (no_life, "magic")]:
            token = link.split("/")[-1]
            query = json.loads(gzip.decompress(base64.urlsafe_b64decode(token + "===")))
            if link == no_life:
                thresholds = {item["id"]: item["value"]["min"] for item in query["stats"][1]["filters"]}
                assert thresholds["explicit.stat_736967255"] == 35
                assert thresholds["explicit.stat_3962278098"] == 35
                assert thresholds["explicit.stat_4067062424"] == 26.5
            filters = query["filters"]["type_filters"]["filters"]
            assert filters["rarity"]["option"] == rarity
            assert filters["ilvl"] == {"min": 75, "max": 81}
            assert len(query["stats"][0]["filters"]) == count
            assert [len(group["filters"]) for group in query["stats"][1:]] == (
                [1 if link == life else 7, 5] if rarity == "magic" else []
            )


@pytest.mark.django_db
def test_magic_rings_page_without_market(admin_client, monkeypatch):
    monkeypatch.setattr(GuidePrices, "market", lambda self, category: ({}, True))
    assert b"magic-rings" in admin_client.get("/poe2/craft/").content
    page = admin_client.get("/poe2/craft/magic-rings/")
    assert page.status_code == 200
    assert b"magic-rings.js" in page.content
    assert b"increased Chaos Damage" in page.content
    assert b"increased Fire Damage" in page.content
    assert b"Cold Damage to Attacks" in page.content
    assert b"ring-rates" in page.content
    assert b"poe.ninja prices in chaos" not in page.content
    assert page.content.count(b"trade2/search") == 10
    assert b'id="save"' in page.content
    assert b'No Life' in page.content
    assert b'sale-1-0-0' not in page.content
    token = page.content.split(b"trade2/search/poe2/Conquerors%20of%20Wraeclast/")[1].split(b'"')[0]
    query = json.loads(gzip.decompress(base64.urlsafe_b64decode(token + b"===")))
    filters = query["filters"]["type_filters"]["filters"]
    assert filters["ilvl"] == {"min": 75}
    assert filters["rarity"]["option"] == "normal"
    assert len(query["stats"][1]["filters"]) == 6


def test_sale_groups_match_weighted_targets():
    prices = Mock(league="Test")
    prices.market.return_value = ({}, True)
    context = MagicRings.calculate(prices)
    for pools in context["levels"].values():
        for pool in pools:
            assert pool["lifeShare"] == pytest.approx(1000 / 4000)

    def explicit_groups(url):
        token = url.split("/")[-1]
        query = json.loads(gzip.decompress(base64.urlsafe_b64decode(token + "===")))
        return [[item["id"] for item in group["filters"]] for group in query["stats"][1:]]

    for _, _, life, no_life in context["bases"]:
        prefixes, suffixes = explicit_groups(no_life)
        assert len(prefixes) == 7 and len(suffixes) == 5
        assert "explicit.stat_3299347043" not in prefixes
        assert explicit_groups(life) == [["explicit.stat_3299347043"], suffixes]
