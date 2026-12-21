from decimal import Decimal


class AberrationBudget:
    bosses = (
        (
            "Olroth, Origin of the Fall",
            "https://www.poe2wiki.net/wiki/Olroth,_Origin_of_the_Fall",
            (
                ("UniqueWeapons", "Olrovasara", "42"),
                ("UniqueArmours", "Keeper of the Arc", "32"),
                ("UniqueArmours", "Svalinn", "11"),
                ("UniqueJewels", "Heroic Tragedy", "12.5"),
                ("UniqueFlasks", "Olroth's Resolve", "<1"),
                ("Fragments", "Olroth's Reliquary Key", "≈1.5"),
            ),
            (
                ("LineageSupportGems", "Uhtred's Augury", "<1"),
                ("LineageSupportGems", "Uhtred's Exodus", "18"),
                ("LineageSupportGems", "Uhtred's Omen", "3"),
            ),
        ),
        (
            "The Aberration",
            "https://www.poe2wiki.net/wiki/The_Aberration",
            (
                ("UniqueArmours", "Eyes of the Runefather", "37", "Venerable Starlit Ore"),
                ("UniqueWeapons", "Duality", "37", "Warding Starlit Ore"),
                ("UniqueAccessories", "Eventide Petals", "15", "Veridical Starlit Ore"),
                ("UniqueArmours", "The Unleashed", "8", "Revered Starlit Ore"),
                ("UniqueWeapons", "Twisted Empyrean", "3"),
            ),
            (
                ("LineageSupportGems", "Olroth's Conviction", "5"),
                ("LineageSupportGems", "Olroth's Hubris", "5"),
                ("Runes", "Emergent Protection", "3.5"),
                ("Runes", "Emergent Instinct", "3"),
                ("Runes", "Emergent Possibility", "2"),
                ("Runes", "Emergent Vigour", "0.7"),
            ),
        ),
    )

    def __init__(self, prices):
        self.prices = prices

    def calculate(self, *, only_pinnacle=False):
        self.stale = False
        if only_pinnacle:
            costs = {"The Triskelion Reforged": self._price("Fragments", "The Triskelion Reforged")}
            encounters = self.bosses[-1:]
        else:
            costs = {
                "Expedition Logbook": self._price("Expedition", "Expedition Logbook"),
                "Olroth's Saga": self._price("Ritual", "Olroth's Saga"),
            }
            encounters = self.bosses
        cost = sum(costs.values()) if None not in costs.values() else None
        bosses = []
        for name, wiki, guaranteed, additional in encounters:
            rows = [self._drop(*drop) for drop in guaranteed + additional]
            values = [row["expected"] for row in rows if row["expected"] is not None]
            bosses.append({
                "name": name, "wiki": wiki, "rows": rows, "additional_start": len(guaranteed),
                "total": sum(values) if values else None, "missing": len(rows) - len(values),
            })
        gross = sum(boss["total"] or 0 for boss in bosses) or None
        net = gross - cost if gross is not None and cost is not None else None
        return {
            "only_pinnacle": only_pinnacle,
            "costs": costs, "cost": cost, "bosses": bosses, "gross": gross, "net": net,
            "multiple": gross / cost if gross is not None and cost else None,
            "return_percent": net * 100 / cost if net is not None and cost else None,
            "missing": sum(boss["missing"] for boss in bosses), "stale": self.stale,
        }

    def _price(self, category, name):
        market, stale = self.prices.market(category)
        self.stale |= stale
        quote = market.get(name.casefold())
        return Decimal(quote["chaos"]) if quote else None

    def _drop(self, category, name, rate, ore=None):
        if category in ("UniqueArmours", "UniqueWeapons", "UniqueAccessories"):
            name = f"Runemastered {name}"
        price = self._price(category, name)
        percent = Decimal("0.5" if rate == "<1" else rate.removeprefix("≈"))
        return {
            "name": name, "ore": ore, "rate": rate, "price": price,
            "expected": price * percent / 100 if price is not None else None,
        }
