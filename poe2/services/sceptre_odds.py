from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from itertools import product


@dataclass(frozen=True)
class Family:
    name: str
    weights: tuple
    first: float = 0
    second: float = 0

    def tiers(self, floor):
        total = self.weights[floor]
        second = min(self.second, total - self.first)
        return self.first, second, total - self.first - second


def _flat(name, high, low, minimum, premium):
    # Trade compares the mean of the two independently rolled endpoints.
    def share(bounds, threshold):
        start, end, lower, upper = bounds
        rolls = list(product(range(start, end + 1), range(lower, upper + 1)))
        return sum(a + b >= 2 * threshold for a, b in rolls) / len(rolls)

    first = 200 * share(high, premium)
    useful = 200 * share(high, minimum) + 300 * share(low, minimum)
    return Family(name, (3900, 1900, 1900, 1400), first, useful - first)


# PoE2DB Sceptres, normal pool at ilvl 82+. Total family weights at floors
# 1, 35, 40 and 50, then useful T1 and T2-only weights. Command blocks AllDamage.
PREFIX_POOL = (
    Family("Spirit", (4350, 750, 750, 350), 50, 100),
    Family("Minion Skills", (4, 2, 2, 2), 1, 1),
    _flat("Lightning", (1, 4, 60, 71), (1, 3, 48, 59), 25, 32),
    _flat("Fire", (25, 29, 39, 45), (20, 24, 31, 38), 25, 32),
    _flat("Cold", (21, 24, 32, 37), (16, 20, 25, 31), 20, 26),
    _flat("Physical", (12, 19, 22, 32), (10, 15, 18, 26), 16, 21),
    Family("Mana", (11000, 6000, 5000, 4000)),
    Family("Spirit and Mana", (4300, 1300, 700, 300)),
)
SUFFIX_POOL = (
    Family("All Resistances", (4800, 3200, 3200, 2400), 800, 800),
    Family("Critical Hit Chance", (3875, 875, 875, 375), 125, 250),
    Family("Critical Damage Bonus", (3875, 875, 875, 375), 125, 250),
    Family("Presence Area", (2000, 1500, 1500, 1000), 500, 500),
    Family("Attack Speed", (4000, 2000, 1000, 1000), 1000, 1000),
    Family("Minion Life", (6000, 3000, 3000, 2000), 1000, 1000),
    Family("Cast Speed", (4000, 2000, 1000, 1000)),
    Family("Intelligence", (6000, 3000, 3000, 2250)),
    Family("Strength", (2000, 1000, 1000, 750)),
    Family("Life Regeneration", (10000, 5000, 4000, 3000)),
    Family("Mana Regeneration", (6000, 3000, 3000, 2000)),
    Family("Light Radius", (3000, 1000, 1000, 1000)),
    Family("Requirements", (5000, 3000, 3000, 2000)),
    Family("Puppet Master", (2, 2, 2, 2)),
)


class SceptreOdds:
    # Index in Family.weights, number of ordinary offers modelled.
    finishes = {
        "Exalted Orb": (0, 1), "Greater Exalted Orb": (1, 1), "Perfect Exalted Orb": (3, 1),
        "Preserved Jawbone": (0, 3), "Ancient Jawbone": (2, 3),
    }

    @classmethod
    @lru_cache(maxsize=2)
    def distributions(cls, pure):
        states = cls._bases(pure)
        for _ in range(2):
            states = cls._greater_roll(states)
        results = {}
        for finish, (floor, offers) in cls.finishes.items():
            distribution = defaultdict(float)
            for (blocked, counts), mass in states.items():
                for index, probability in cls._last_roll(blocked, floor, offers):
                    distribution[cls._increment(counts, index)] += mass * probability
            results[finish] = dict(distribution)
        return results

    @staticmethod
    def _bases(pure):
        def candidates(pool):
            for family in pool:
                for tier, weight in enumerate(family.tiers(0)[:1 if pure else 2]):
                    if weight:
                        yield family, tier, weight

        states = {}
        for prefix, suffix in product(candidates(PREFIX_POOL), candidates(SUFFIX_POOL)):
            counts = (1 - prefix[1], prefix[1], 1 - suffix[1], suffix[1])
            states[frozenset((prefix[0], suffix[0])), counts] = prefix[2] * suffix[2]
        total = sum(states.values())
        return {key: weight / total for key, weight in states.items()}

    @staticmethod
    def _increment(counts, index):
        if index is None:
            return counts
        updated = list(counts)
        updated[index] += 1
        return tuple(updated)

    @staticmethod
    @lru_cache(maxsize=4096)
    def _available(blocked):
        # The essence occupies the third possible useful prefix slot.
        prefixes = [family for family in PREFIX_POOL if family not in blocked]
        suffixes = [family for family in SUFFIX_POOL if family not in blocked]
        return ([(family, 0) for family in prefixes] if len(PREFIX_POOL) - len(prefixes) < 2 else []) + (
            [(family, 2) for family in suffixes] if len(SUFFIX_POOL) - len(suffixes) < 3 else []
        )

    @classmethod
    def _greater_roll(cls, states):
        result = defaultdict(float)
        for (blocked, counts), mass in states.items():
            available = cls._available(blocked)
            total = sum(family.weights[1] for family, offset in available)
            for family, offset in available:
                for tier, weight in enumerate(family.tiers(1)):
                    if weight:
                        updated = cls._increment(counts, offset + tier if tier < 2 else None)
                        result[blocked | {family}, updated] += mass * weight / total
        return result

    @classmethod
    @lru_cache(maxsize=16384)
    def _last_roll(cls, blocked, floor, offers):
        available = cls._available(blocked)
        offset = available[0][1]
        totals = [sum(weights) for weights in zip(*(family.tiers(floor) for family, _ in available))]
        total = sum(totals)
        # Approximate the best ordinary offer when revealing a Jawbone.
        miss = (totals[2] / total) ** offers
        no_first = (1 - totals[0] / total) ** offers
        return ((offset, 1 - no_first), (offset + 1, no_first - miss), (None, miss))
