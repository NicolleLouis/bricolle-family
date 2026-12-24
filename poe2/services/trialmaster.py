from decimal import Decimal

from poe2.services.price_input import PriceInput


class TrialmasterBudget:
    fates = ("Victorious", "Deadly", "Cowardly")
    drops = (
        ("UniqueArmours", "Glimpse of Chaos", "45"),
        ("UniqueAccessories", "Zerphi's Genesis", "36"),
        ("UniqueArmours", "Mahuxotl's Machination", "15"),
        ("UniqueArmours", "Hateforge", "2"),
        ("UniqueJewels", "The Adorned", "2"),
        ("Fragments", "The Trialmaster's Reliquary Key", "0.5"),
        ("LineageSupportGems", "Ixchel's Torment", "0.5"),
    )

    def __init__(self, prices):
        self.prices = prices

    def calculate(self, parameters, *, owner=None, save=False):
        form = PriceInput(
            parameters, name="ultimatum", label="Inscribed Ultimatum price",
            owner=owner, guide="the-trialmaster", submitted=save,
        )
        if save and form.save():
            fate = parameters.get("fate")
            return {"saved": True, "selected": fate if fate in self.fates else None}
        self.stale = False
        fates = {label: self._price("Fragments", f"{label} Fate") for label in self.fates}
        best = max(fates, key=fates.get) if None not in fates.values() else None
        selected = parameters.get("fate")
        if selected not in fates:
            selected = best or self.fates[0]
        ultimatum, stale = form.in_chaos(self.prices)
        self.stale |= stale
        costs = {"Inscribed Ultimatum": ultimatum}
        costs.update({f"{label} Fate": price for label, price in fates.items() if label != selected})
        cost = sum(costs.values()) if None not in costs.values() else None
        rows = [self._drop(*drop) for drop in self.drops]
        values = [row["expected"] for row in rows if row["expected"] is not None]
        gross = sum(values) if values else None
        net = gross - cost if gross is not None and cost is not None else None
        return {
            "form": form, "fates": fates, "selected": selected, "best": best,
            "costs": costs, "cost": cost, "total": gross, "net": net,
            "return_percent": net * 100 / cost if net is not None and cost else None,
            "rows": rows, "additional_start": 5, "missing": len(rows) - len(values), "stale": self.stale,
        }

    def _price(self, category, name):
        market, stale = self.prices.market(category)
        self.stale |= stale
        quote = market.get(name.casefold())
        return Decimal(quote["chaos"]) if quote else None

    def _drop(self, category, name, rate):
        price = self._price(category, name)
        return {
            "name": name, "rate": rate, "price": price,
            "expected": price * Decimal(rate) / 100 if price is not None else None,
        }
