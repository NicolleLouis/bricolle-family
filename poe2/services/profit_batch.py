from functools import lru_cache

import numpy as np


class ProfitBatch:
    @classmethod
    def estimate(cls, events, fixed, limit=10_000, minimum=1):
        """Events are (probability, sale minus optional costs). Remaining mass pays zero."""
        probabilities = [float(chance) for chance, payout in events]
        probabilities.append(1 - sum(probabilities))
        returns = [float(payout) for chance, payout in events] + [0.0]
        return cls._simulate(tuple(probabilities), tuple(returns), float(fixed), limit, minimum)

    @staticmethod
    @lru_cache(maxsize=64)
    def _simulate(probabilities, returns, fixed, limit, minimum):
        # Screen consecutive sizes on shared paths. Independently validate candidates
        # with a larger sample and a margin of about three standard errors.
        paths = np.random.default_rng(20261223)
        validation = np.random.default_rng(42)
        boundaries = np.cumsum(probabilities[:-1])
        balances = np.zeros(16384)
        payouts = np.asarray(returns)
        next_check = minimum
        for size in range(1, limit + 1):
            balances += payouts[np.searchsorted(boundaries, paths.random(len(balances)))]
            if size < next_check or np.mean(balances > size * fixed) < 0.75:
                continue
            # Avoid repeating expensive validation for adjacent large batches.
            next_check = min(limit, size + max(1, size // 100))
            counts = validation.multinomial(size, probabilities, size=100_000)
            net = (counts * payouts).sum(axis=1) - size * fixed
            probability = np.mean(net > 1e-10)
            if probability > 0.754:
                return size, float(probability)
        return None, None
