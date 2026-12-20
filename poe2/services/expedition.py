from decimal import Decimal


class ExpeditionBudget:
    loot = {
        "Currency": ("Divine Orb",),
        "Expedition": (
            "Perfect Flux", "Void Flux", "Chilling Flux", "Blazing Flux", "Crackling Flux",
        ),
        "Verisium": (
            "Celestial Alloy", "Transcendent Alloy", "Sovereign Alloy", "The Runefather's Alloy",
        ),
        "Ritual": ("Uhtred's Saga", "Olroth's Saga", "Medved's Saga", "Vorana's Saga"),
        "Runes": (
            "Aldur's Legacy", "Astrid's Creativity", "Serle's Triumph", "Katla's Gloom",
            "Masterwork Rune", "Kolr's Hunt", "Cadigan's Epiphany", "Thrud's Might",
            "Uhtred's Sidereus", "Rune of Renown", "Rune of Reach", "Vorana's Carnage",
            "Rune of Foundations",
        ),
    }

    def __init__(self, prices):
        self.prices = prices

    def calculate(self):
        markets = {
            category: self.prices.market(category)
            for category in self.loot
        }
        costs = {
            name: self._value(markets[category][0], name)
            for category, name in (
                ("Currency", "Orb of Alchemy"),
                ("Expedition", "Expedition Logbook"),
            )
        }
        total = None if None in costs.values() else sum(costs.values())
        rows = [
            self._outcome(markets[category][0], name, total)
            for category, names in self.loot.items()
            for name in names
        ]
        rows.sort(key=lambda row: row["value"] or 0, reverse=True)
        return {
            "costs": costs,
            "total": total,
            "rows": rows,
            "stale": any(stale for _, stale in markets.values()),
        }

    @staticmethod
    def _value(market, name, unit="chaos"):
        quote = market.get(name.casefold())
        return Decimal(quote[unit]) if quote else None

    def _outcome(self, market, name, total):
        value = self._value(market, name)
        divine = self._value(market, name, "divine")
        if divine is not None and divine > 10:
            color = "warning"
        elif value is None or total is None:
            color = "light"
        elif value >= total:
            color = "success"
        else:
            color = "info"
        return dict(name=name, value=value, color=color)
