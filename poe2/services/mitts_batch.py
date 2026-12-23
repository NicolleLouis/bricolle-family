from decimal import Decimal
from functools import lru_cache
from math import ceil

import numpy as np


class MittsBatch:
    limit = 10_000
    gold_per_base = 2_100

    def __init__(self, strategy, base, sale):
        self.fixed = base + Decimal(strategy["price"])
        self.sale = sale
        self.extra = Decimal(strategy["extra_price"] or 0)
        self.eligible = Decimal(strategy["eligible"]) / 100
        self.hit = float(strategy["chance"] / 100)
        self.armour = float(strategy.get("armour_chance", 0) / 100)
        self.resistance = float(strategy.get("resistance_chance", 0) / 100)
        self.events = strategy.get("events", [])
        self.purchases = strategy.get("purchases", {})
        self.total = strategy.get("total", 1)
        augmented_hit = (self.hit - float(strategy["direct"] / 100) if "direct" in strategy
                         else float(self.eligible * strategy["conditional"] / 100))
        self.on_hit = augmented_hit / self.hit
        self.on_miss = (float(self.eligible) - augmented_hit) / (1 - self.hit)

    def plan(self):
        if self.armour or self.resistance:
            return self._mixed_plan()
        # The number of sales needed jumps at cost boundaries, so scan in order.
        failure_counts = lru_cache(maxsize=256)(self._miss_cumulative)
        hit_counts = lru_cache(maxsize=256)(self._hit_distribution)
        for size in range(1, self.limit + 1):
            probability = self._probability(size, failure_counts, hit_counts)
            if probability > 0.75:
                return self._shopping_list(size, probability)
        return None

    def _shopping_list(self, size, probability):
        quantities = {}
        budget = average = size * self.fixed
        for quality, purchase in self.purchases.items():
            count = Decimal(size * purchase["weight"]) / self.total
            quantities[quality] = ceil(count)
            budget += quantities[quality] * purchase["price"]
            average += count * purchase["price"]
        quantity = ceil(size * self.eligible)
        if not self.purchases:
            budget += quantity * self.extra
            average += size * self.eligible * self.extra
        return {
            "size": size, "probability": probability * 100,
            "augmentations": sum(quantities.values()) if quantities else quantity, "gold": size * self.gold_per_base,
            "budget": budget, "quantities": quantities,
            "average": average,
            "simulated": bool(self.armour or self.resistance),
        }

    def _mixed_plan(self):
        probabilities = [float(chance) for chance, payout in self.events]
        probabilities.append(1 - sum(probabilities))
        returns = [float(payout) for chance, payout in self.events] + [0.0]
        size, probability = self._simulate(tuple(probabilities), tuple(returns), float(self.fixed), self.limit)
        return self._shopping_list(size, probability) if size else None

    @staticmethod
    @lru_cache(maxsize=64)
    def _simulate(probabilities, returns, fixed, limit):
        # Screen consecutive sizes on shared paths. Independently validate candidates
        # with a larger sample and a margin of about three standard errors.
        paths = np.random.default_rng(20261223)
        validation = np.random.default_rng(42)
        boundaries = np.cumsum(probabilities[:-1])
        balances = np.zeros(16384)
        payouts = np.asarray(returns)
        for size in range(1, limit + 1):
            balances += payouts[np.searchsorted(boundaries, paths.random(len(balances)))]
            if np.mean(balances > size * fixed) < 0.75:
                continue
            counts = validation.multinomial(size, probabilities, size=100_000)
            net = (counts * payouts).sum(axis=1) - size * fixed
            probability = np.mean(net > 1e-10)
            if probability > 0.754:
                return size, float(probability)
        return None, None

    def _probability(self, size, failure_counts, hit_counts):
        # Condition on sales. Augmentation is correlated with success, so split
        # its count into two independent binomials given the number of sales.
        fixed = size * self.fixed
        mass = (1 - self.hit) ** size
        loss = 0.0
        for sales in range(size + 1):
            margin = sales * self.sale - fixed
            if margin <= 0:
                loss += mass
            elif not self.extra or margin > size * self.extra:
                break
            else:
                maximum = ceil(margin / self.extra) - 1
                misses = failure_counts(size - sales)
                hits = hit_counts(sales)
                # The CDF has padding for counts below zero and above all misses.
                indices = np.clip(maximum + 1 - np.arange(len(hits)), 0, len(misses) - 1)
                loss += mass * (1 - float(hits @ misses[indices]))
            if loss >= 0.25:
                return 0.0
            mass *= (size - sales) * self.hit / ((sales + 1) * (1 - self.hit))
            if sales > size * self.hit and mass < 1e-16:
                break
        return 1 - loss

    def _miss_cumulative(self, count):
        distribution = self._binomial(count, self.on_miss)
        return np.concatenate(([0.0], distribution.cumsum(), [1.0]))

    def _hit_distribution(self, count):
        return self._binomial(count, self.on_hit)

    @staticmethod
    def _binomial(count, probability):
        # Start at the mode to avoid underflow for large batches.
        mode = int((count + 1) * probability)
        odds = probability / (1 - probability)
        weights = np.ones(count + 1)
        lower = np.arange(mode, 0, -1)
        upper = np.arange(mode + 1, count + 1)
        weights[:mode] = np.cumprod(lower / ((count - lower + 1) * odds))[::-1]
        weights[mode + 1:] = np.cumprod((count - upper + 1) * odds / upper)
        return weights / weights.sum()
