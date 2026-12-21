from decimal import Decimal


class EssenceReroll:
    minimum_sale_price = Decimal("0.5")

    # Observed frequencies in basis points, excluding recycled Infinite outcomes.
    outcome_weights = {
        "enhancement": 1052,
        "the mind": 944,
        "the body": 923,
        "electricity": 730,
        "grounding": 622,
        "abrasion": 622,
        "ice": 579,
        "alacrity": 579,
        "sorcery": 579,
        "battle": 536,
        "flames": 536,
        "insulation": 472,
        "seeking": 408,
        "haste": 343,
        "thawing": 322,
        "command": 322,
        "opulence": 236,
        "ruin": 193,
    }

    @classmethod
    def _expected_revenue(cls, rank, quotes):
        revenue = Decimal(0)
        for outcome, weight in cls.outcome_weights.items():
            price = quotes.get(f"{rank.lower()} essence of {outcome}", Decimal(0))
            if price >= cls.minimum_sale_price:
                revenue += price * weight
        return revenue / sum(cls.outcome_weights.values())

    @classmethod
    def calculate(cls, prices):
        market, stale = prices.market("Essences")
        chaos_per_exalted = Decimal(market.get("exalted orb", {}).get("chaos", "0"))
        groups = {}
        for name, quote in market.items():
            if name.startswith(("greater essence of ", "perfect essence of ")):
                rank = name.split()[0].title()
                groups.setdefault(rank, {})[name] = Decimal(quote["chaos"])

        reroll, sell, averages = [], [], []
        for rank, quotes in sorted(groups.items()):
            expected = cls._expected_revenue(rank, quotes)
            averages.append({"rank": rank, "count": len(quotes), "expected": expected})
            for name, price in quotes.items():
                cost = 3 * price
                gain = expected - cost
                yield_percent = gain * 100 / cost
                if yield_percent >= 50:
                    rows = reroll
                elif gain <= 0 and price >= cls.minimum_sale_price:
                    rows = sell
                else:
                    continue
                display_price = price / chaos_per_exalted if gain > 0 and chaos_per_exalted else price
                rows.append({
                    "name": name.title().replace(" Of ", " of ").replace(" The ", " the "),
                    "price": display_price,
                    "cost": 3 * display_price,
                    "gain": gain,
                    "yield_percent": yield_percent,
                })

        reroll.sort(key=lambda row: (-row["gain"], row["name"]))
        sell.sort(key=lambda row: (-row["price"], row["name"]))
        return {
            "stale": stale,
            "minimum_sale_price": cls.minimum_sale_price,
            "exalted_per_chaos": 1 / chaos_per_exalted if chaos_per_exalted else None,
            "averages": averages,
            "sections": [("À reroll", reroll), ("À vendre", sell)],
        }
