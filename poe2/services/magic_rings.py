import base64
import gzip
import json
from urllib.parse import quote


# PoE2DB Rings, normal pool, 2026-12-21. Each family lists (level, weight)
# in ascending order. Keep levels above 81 for global tier numbering.
PREFIXES = {
    "ColdDamage": [
        (1, 500), (8, 500), (16, 500), (33, 500), (46, 500), (54, 500),
        (60, 400), (65, 300), (75, 200),
    ],
    "ColdDamagePercentage": [
        (8, 500), (16, 500), (33, 500), (46, 500), (65, 500), (75, 500),
    ],
    "FireDamage": [
        (1, 500), (8, 500), (16, 500), (33, 500), (46, 500), (54, 500),
        (60, 400), (65, 300), (75, 200),
    ],
    "FireDamagePercentage": [
        (8, 500), (16, 500), (33, 500), (46, 500), (65, 500), (75, 500),
    ],
    "IncreasedAccuracy": [
        (1, 800), (11, 800), (18, 800), (26, 800), (36, 800), (48, 800),
        (58, 800), (67, 400),
    ],
    "IncreasedChaosDamage": [
        (8, 500), (16, 500), (33, 500), (46, 500), (65, 500), (75, 500),
    ],
    "IncreasedEvasionRating": [
        (1, 1000), (11, 1000), (16, 1000), (25, 1000), (33, 1000), (46, 1000),
        (54, 1000), (65, 1000), (70, 1000),
    ],
    "IncreasedLife": [
        (1, 1000), (6, 1000), (16, 1000), (24, 1000), (33, 1000), (38, 1000),
        (46, 1000), (54, 1000),
    ],
    "IncreasedMana": [
        (1, 1000), (6, 1000), (16, 1000), (25, 1000), (33, 1000), (38, 1000),
        (46, 1000), (54, 1000), (60, 1000), (65, 1000), (70, 1000), (75, 1000),
    ],
    "ItemFoundRarityIncreasePrefix": [
        (10, 1000), (29, 1000), (47, 1000),
    ],
    "LightningDamage": [
        (1, 500), (8, 500), (16, 500), (33, 500), (46, 500), (54, 500),
        (60, 400), (65, 300), (75, 200),
    ],
    "LightningDamagePercentage": [
        (8, 500), (16, 500), (33, 500), (46, 500), (65, 500), (75, 500),
    ],
    "PhysicalDamage": [
        (1, 1000), (8, 1000), (16, 1000), (33, 1000), (46, 1000), (54, 1000),
        (60, 800), (65, 600), (75, 400),
    ],
}

SUFFIXES = {
    "AllAttributes": [
        (1, 400), (11, 400), (22, 400), (33, 400),
    ],
    "AllResistances": [
        (12, 800), (26, 800), (40, 800), (54, 800), (68, 800),
    ],
    "ChaosResistance": [
        (16, 250), (30, 250), (44, 250), (56, 250), (68, 250), (81, 250),
    ],
    "ColdResistance": [
        (1, 1000), (14, 1000), (26, 1000), (38, 1000), (50, 1000), (60, 1000),
        (71, 1000), (82, 1000),
    ],
    "Dexterity": [
        (1, 1000), (11, 1000), (22, 1000), (33, 1000), (44, 1000), (55, 1000),
        (66, 1000), (74, 1000),
    ],
    "FireResistance": [
        (1, 1000), (12, 1000), (24, 1000), (36, 1000), (48, 1000), (60, 1000),
        (71, 1000), (82, 1000),
    ],
    "IncreasedCastSpeed": [
        (1, 1), (18, 1), (35, 1), (51, 1), (60, 1),
    ],
    "Intelligence": [
        (1, 1000), (11, 1000), (22, 1000), (33, 1000), (44, 1000), (55, 1000),
        (66, 1000), (74, 1000),
    ],
    "ItemFoundRarityIncrease": [
        (3, 1000), (24, 1000), (40, 1000),
    ],
    "LifeGainedFromEnemyDeath": [
        (1, 750), (11, 750), (22, 750), (33, 750), (44, 750), (55, 750),
    ],
    "LifeLeech": [
        (21, 1000), (38, 1000),
    ],
    "LifeRegeneration": [
        (1, 1000), (5, 1000), (11, 1000), (17, 1000), (26, 1000), (35, 1000),
        (47, 1000),
    ],
    "LightRadiusAndManaRegeneration": [
        (8, 1000), (15, 1000), (30, 1000),
    ],
    "LightningResistance": [
        (1, 1000), (13, 1000), (25, 1000), (37, 1000), (49, 1000), (60, 1000),
        (71, 1000), (82, 1000),
    ],
    "ManaGainedFromEnemyDeath": [
        (1, 750), (12, 750), (23, 750), (34, 750), (45, 750), (56, 750),
    ],
    "ManaLeech": [
        (21, 1000), (38, 1000),
    ],
    "ManaRegeneration": [
        (1, 1000), (18, 1000), (29, 1000), (42, 1000), (55, 1000), (79, 1000),
    ],
    "Strength": [
        (1, 1000), (11, 1000), (22, 1000), (33, 1000), (44, 1000), (55, 1000),
        (66, 1000), (74, 1000),
    ],
}

# Family, accepted tiers, Trade stat ID and Trade minimum.
TARGETS = {
    "IncreasedLife": (1, 3299347043, 120),
    "PhysicalDamage": (1, 3032590688, 21),
    "ItemFoundRarityIncreasePrefix": (1, 3917489142, 16),
    "LightningDamage": (1, 1754445556, 32),
    "FireDamage": (1, 1573130764, 30),
    "IncreasedChaosDamage": (1, 736967255, 35),
    "FireDamagePercentage": (1, 3962278098, 35),
    "ColdDamage": (1, 4067062424, 26.5),  # Minimum average of the T1 endpoints (21 and 32).
    "LightningResistance": (2, 1671376347, 36),
    "FireResistance": (2, 3372524247, 36),
    "ColdResistance": (2, 4220027924, 36),
    "ChaosResistance": (2, 2923486259, 20),
    "AllResistances": (1, 2901986750, 15),
}


class MagicRings:
    qualities = {"Normal": 1, "Greater": 44, "Perfect": 70}
    bases = {
        "Sapphire · Ruby · Topaz · Amethyst": ("ColdResistance", "FireResistance",
                                               "LightningResistance", "ChaosResistance"),
        "Prismatic": ("AllResistances",),
        "Gold": ("ItemFoundRarityIncreasePrefix",),
    }

    @classmethod
    def calculate(cls, prices):
        market, stale = prices.market("Currency")
        names = ["Exalted Orb", "Divine Orb"]
        for operation in ("Transmutation", "Augmentation"):
            for quality in cls.qualities:
                prefix = "" if quality == "Normal" else quality + " "
                names.append(f"{prefix}Orb of {operation}")
        levels = {
            level: [cls._odds(level, minimum) for minimum in cls.qualities.values()]
            for level in range(75, 82)
        }
        return {
            "levels": levels,
            "qualities": list(cls.qualities),
            "stale": stale,
            "rates": [market.get(name.lower(), {}).get("chaos") for name in names],
            "bases": [
                (name, cls._trade(prices.league, families),
                 cls._trade(prices.league, families, {"IncreasedLife"}),
                 cls._trade(prices.league, families, PREFIXES.keys() - {"IncreasedLife"}))
                for name, families in cls.bases.items()
            ],
        }

    @staticmethod
    def _pool(families, level, minimum):
        total = 0
        hits = {}
        for family, rolls in families.items():
            available = [(tier, required, weight)
                         for tier, (required, weight) in enumerate(reversed(rolls), 1)
                         if required <= level]
            # Minimum Modifier Level preserves the best available roll of a
            # family that would otherwise disappear entirely.
            threshold = min(minimum, available[0][1])
            for tier, required, weight in available:
                if required >= threshold:
                    total += weight
                    if family in TARGETS and tier <= TARGETS[family][0]:
                        hits[family] = hits.get(family, 0) + weight
        return hits, total

    @classmethod
    def _odds(cls, level, minimum):
        prefix_hits, prefixes = cls._pool(PREFIXES, level, minimum)
        suffix_hits, suffixes = cls._pool(SUFFIXES, level, minimum)
        prefix = sum(prefix_hits.values())
        suffix = sum(suffix_hits.values())
        total = prefixes + suffixes
        return {
            "prefix": prefix / total, "suffix": suffix / total,
            "addPrefix": prefix / prefixes, "addSuffix": suffix / suffixes,
            "lifeShare": prefix_hits["IncreasedLife"] / prefix,
            "weights": [prefix, prefixes, suffix, suffixes],
        }

    @staticmethod
    def _trade(league, families, prefixes=None):
        def count(filters):
            return {"type": "count", "value": {"min": 1}, "filters": filters}

        stats = [count([{"id": f"implicit.stat_{TARGETS[name][1]}"} for name in families])]
        if prefixes:
            for pool in (prefixes, SUFFIXES):
                stats.append(count([
                    {"id": f"explicit.stat_{identifier}", "value": {"min": minimum}}
                    for name, (_, identifier, minimum) in TARGETS.items() if name in pool
                ]))
        query = {
            "status": {"option": "securable"},
            "stats": stats,
            "filters": {"type_filters": {"filters": {
                "category": {"option": "accessory.ring"},
                "ilvl": {"min": 75, "max": 81},
                "rarity": {"option": "magic" if prefixes else "normal"},
            }}},
        }
        payload = gzip.compress(json.dumps(query).encode(), mtime=0)
        token = base64.urlsafe_b64encode(payload).decode().rstrip("=")
        return f"https://www.pathofexile.com/trade2/search/poe2/{quote(league)}/{token}"
