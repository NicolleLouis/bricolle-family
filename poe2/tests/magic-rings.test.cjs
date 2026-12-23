const test = require("node:test");
const assert = require("node:assert/strict");
const RingCalculator = require("../../static/poe2/magic-rings.js");

const pools = [
    {prefix: 0.1, suffix: 0.2, addPrefix: 0.2, addSuffix: 0.4},
    {prefix: 0.2, suffix: 0.3, addPrefix: 0.4, addSuffix: 0.6},
    {prefix: 0.2, suffix: 0.4, addPrefix: 0.4, addSuffix: 0.8},
].map(pool => ({...pool, lifeShare: 0.5}));
const rates = [1, 25, 2, 3, 5, 1, 4, 10];

test("augmentation rolls the opposite side and costs nothing after a miss", () => {
    const strategies = RingCalculator.strategies(pools, rates, 1, 100, 100);
    assert.equal(strategies.length, 9);
    const strategy = strategies[2];
    assert.ok(Math.abs(strategy.success - 0.16) < 1e-10);
    assert.equal(strategy.gain, strategy.success);
    assert.ok(Math.abs(strategy.cost - 6) < 1e-10);
    assert.ok(Math.abs(strategy.profit - 10) < 1e-10);
});

test("breaking even on a hit is not a positive gain", () => {
    const strategy = RingCalculator.strategies(pools, rates, 1, 13, 13)[2];
    assert.equal(strategy.gain, 0);
    assert.ok(strategy.profit < 0);
});

test("batch scales expectations and uses independent attempts", () => {
    const strategy = {
        advance: 0.5, success: 0.25, start: 3, extra: 2, cost: 4, profit: -1,
        distribution: [{price: 12, chance: 0.125}, {price: 12, chance: 0.125}],
    };
    const result = RingCalculator.batch(strategy, 10);
    assert.equal(result.augmentations, 5);
    assert.equal(result.cost, 40);
    assert.equal(result.profit, -10);
    assert.equal(result.returnOnCost, -0.25);
    assert.equal(result.sales, 2.5);
    // Three sales only break even at best. Four win unless at least nine
    // augmentations were used. Five or more always win.
    assert.ok(result.profitChance < 1 - 0.75 ** 10);
    assert.ok(result.profitChance > 0);
});

test("Life and No Life are weighted across both orders, including unsold rings", () => {
    const weighted = [{...pools[0], lifeShare: 0.25}, {...pools[1], lifeShare: 0.5}];
    const result = RingCalculator.strategies(weighted, rates, 1, 0, 100)[1];
    const life = 0.1 * 0.25 * 0.6 + 0.2 * 0.4 * 0.5;
    const noLife = result.success - life;
    assert.ok(Math.abs(result.gain - noLife) < 1e-10);
    assert.ok(Math.abs(result.profit - (100 * noLife - 4.2)) < 1e-10);
    assert.equal(result.distribution.length, 2);
    assert.ok(Math.abs(result.distribution[0].chance - life) < 1e-10);
});

test("batch profit agrees with exhaustive enumeration of all four outcomes", () => {
    for (const strategy of RingCalculator.strategies(pools, rates, 1, 8, 27)) {
        const {advance, success, start, extra, distribution} = strategy;
        const outcomes = [
            [1 - advance, -start],
            [advance - success, -start - extra],
            ...distribution.map(item => [item.chance, item.price - start - extra]),
        ];
        function enumerate(left, profit) {
            if (!left) return Number(profit > 0);
            return outcomes.reduce((sum, [chance, net]) => sum + chance * enumerate(left - 1, profit + net), 0);
        }
        for (const count of [1, 2, 5]) {
            assert.ok(Math.abs(RingCalculator.profitChance(strategy, count) - enumerate(count, 0)) < 1e-12);
        }
    }
});

test("a break-even batch never counts as profitable", () => {
    const strategy = RingCalculator.strategies(pools, rates, 1, 13, 13)[2];
    assert.equal(RingCalculator.profitChance(strategy, 50), 0);
});

test("large symmetric batches remain stable", () => {
    const strategy = {start: 1, extra: 1, advance: 1, success: 0.5, profit: 0,
        distribution: [{price: 4, chance: 0.25}, {price: 4, chance: 0.25}]};
    for (const count of [99999, 100001]) {
        assert.ok(Math.abs(RingCalculator.profitChance(strategy, count) - 0.5) < 1e-7);
    }
});

test("shopping subtotals match the expected cost for every orb pair", () => {
    for (const strategy of RingCalculator.strategies(pools, rates, 2, 8, 27)) {
        const batch = RingCalculator.batch(strategy, 50);
        assert.equal(strategy.purchase, 2);
        assert.equal(strategy.transmutationPrice, rates[2 + strategy.transmutation]);
        const total = 50 * strategy.purchase + 50 * strategy.transmutationPrice + batch.augmentations * strategy.extra;
        assert.ok(Math.abs(total - batch.cost) < 1e-10);
    }
});

test("cards convert small net amounts only when an exalt quote is available", () => {
    assert.equal(RingCalculator.profitLabel(0.0712, 0.02), "3.56 Exalted Orbs");
    assert.equal(RingCalculator.profitLabel(-0.5, 0.02), "-25 Exalted Orbs");
    assert.equal(RingCalculator.profitLabel(1, 0.02), "1 chaos");
    assert.equal(RingCalculator.profitLabel(0.5, NaN), "0.5 chaos");
});

test("net return compares profit to average investment", () => {
    assert.equal(RingCalculator.returnOnCost({profit: 1, cost: 4}), 0.25);
    assert.equal(RingCalculator.returnOnCost({profit: -1, cost: 2}), -0.5);
    assert.ok(Number.isNaN(RingCalculator.returnOnCost({profit: 1, cost: 0})));
});
