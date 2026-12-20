from decimal import Decimal


class LogbookBudget:
    def __init__(self, prices):
        self.prices = prices

    def calculate(self):
        tablets, stale_tablets = self.prices.market("PrecursorTablets")
        quotes = {
            rarity: self._cost(tablets, f"expedition tablet, {rarity}", 1)
            for rarity in ("normal", "magic", "rare")
        }
        currency, stale_currency = self.prices.market("Currency")
        expedition, stale_expedition = self.prices.market("Expedition")
        budget = {
            "stale": stale_currency or stale_expedition or stale_tablets,
            "quotes": quotes,
            "logbook": self._cost(expedition, "expedition logbook", 1),
            "alchemy": self._cost(currency, "orb of alchemy", 10),
            "exalted": self._cost(currency, "exalted orb", 20),
        }
        if budget["alchemy"] is not None and budget["exalted"] is not None:
            budget["six_mod_orbs"] = budget["alchemy"] + budget["exalted"]
        offers = {rarity: price for rarity, price in quotes.items() if price is not None}
        if offers:
            rarity = min(offers, key=offers.get)
            tablet = offers[rarity]
            budget.update(rarity=rarity.title(), tablet=tablet)
            if budget["alchemy"] is not None:
                budget["cheap"] = budget["alchemy"] + 2 * tablet
            if "six_mod_orbs" in budget:
                budget["six_mods"] = budget["six_mod_orbs"] + 3 * tablet
        return budget

    @staticmethod
    def _cost(market, name, quantity):
        if name in market:
            return Decimal(market[name]["chaos"]) * quantity
        return None
