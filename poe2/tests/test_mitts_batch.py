from decimal import Decimal
from itertools import product

import pytest

from poe2.services.mitts_batch import MittsBatch


def test_strict_profit_and_strict_probability():
    strategy = dict(price="1", extra_price=None, eligible=0, chance=50, conditional=0)
    # Two attempts give exactly 75% for one hit. At three, one sale breaks even.
    batch = MittsBatch(strategy, Decimal(0), Decimal(3))
    batch.limit = 4
    assert batch.plan() is None
    batch.limit = 5
    plan = batch.plan()
    assert plan["size"] == 5
    assert plan["probability"] == pytest.approx(81.25)
    assert plan["augmentations"] == 0
    assert plan["budget"] == plan["average"] == 5
    assert plan["gold"] == 10_500


def test_conditional_cost_against_enumerated_outcomes():
    strategy = dict(price="1", extra_price="1", eligible=50, chance=50, conditional=75)
    # Eight equally likely outcomes: direct hit, three augmented hits,
    # one augmented miss and three direct misses.
    outcomes = [4, 3, 3, 3, -2, -1, -1, -1]
    plan = MittsBatch(strategy, Decimal(0), Decimal(5)).plan()
    for size in range(1, 6):
        wins = sum(sum(results) > 0 for results in product(outcomes, repeat=size))
        probability = wins / 8**size
        if size < 5:
            assert probability <= 0.75
    assert plan["size"] == 5
    assert plan["probability"] == pytest.approx(100 * probability)
    assert plan["augmentations"] == 3
    assert plan["average"] == Decimal("7.5")
    assert plan["budget"] == 8
    assert plan["gold"] == 10_500
