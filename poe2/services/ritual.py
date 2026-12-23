from decimal import Decimal


class RitualBudget:
    king = (
        ("UniqueAccessories", "Ingenuity", "23–34"),
        ("UniqueWeapons", "The Burden of Shadows", "8"),
        ("UniqueArmours", "Pragmatism", "6"),
        ("UniqueJewels", "From Nothing", "11"),
        ("Fragments", "Ritualistic Reliquary Key", "0.5"),
    )
    omens = {
        "35–40": ("Resurgence", "Bartering", "Greater Exaltation", "Gambling", "Refreshment"),
        "10–17": (
            "Chaotic Rarity", "Chaotic Quantity", "Dextral Exaltation",
            "Sinistral Exaltation", "the Ancients", "Amelioration",
        ),
        "2.5–4": (
            "Catalysing Exaltation", "Dextral Crystallisation",
            "Sinistral Crystallisation", "Whittling", "the Blessed",
        ),
        "<1": (
            "Dextral Erasure", "Sinistral Erasure", "Dextral Annulment",
            "Sinistral Annulment", "Sanctification", "Chance",
        ),
    }
    bodach = (
        ("UniqueArmours", "Vestige of Darkness", "56"),
        ("UniqueArmours", "Forgotten Warden", "26"),
        ("UniqueWeapons", "Sylvan's Effigy", "10"),
        ("UniqueWeapons", "Liminal Coil", "5"),
        ("UniqueWeapons", "Periphery", "5"),
        ("LineageSupportGems", "Mórrigan's Insight", "5"),
        ("Idols", "Carved Mischief", "6"),
        ("Idols", "Carved Majesty", "2"),
        ("Idols", "Carved Tenacity", "1"),
        ("Idols", "Carved Cunning", "<1"),
    )

    def __init__(self, prices):
        self.prices = prices

    def calculate(self):
        self.stale = False
        audience = self._price("Fragments", "An Audience with the King")
        head = self._price("Fragments", "Head of the King")
        call = self._price("Fragments", "Call of the Shadows")
        calls = call * 5 if call else None
        omens = tuple(
            ("Ritual", f"Omen of {name}", rate)
            for rate, names in self.omens.items() for name in names
        )
        king = self._boss("The King in the Mists", self.king + omens)
        bodach = self._boss("The Bodach", self.bodach)
        routes = [
            self._route("Audience", audience, "Sell Head of the King", [king], head),
            self._route("Audience", audience, "Sell all 5 Calls", [king], calls),
            self._route("Audience", audience, "Defeat The Bodach", [king, bodach]),
            self._route("Head", head, "Sell all 5 Calls", [], calls),
            self._route("Head", head, "Defeat The Bodach", [bodach]),
            self._route("5 Calls", calls, "Defeat The Bodach", [bodach]),
        ]
        routes.sort(key=lambda route: (route["net"] is not None, route["net"]), reverse=True)
        ranked = [route for route in routes if route["net"] is not None]
        return {
            "routes": routes, "bosses": [king, bodach], "call": call, "stale": self.stale,
            "best_net": ranked[0]["net"] if ranked else None,
            "best_return": max((route["return_percent"] for route in ranked), default=None),
            "partial": any(route["missing"] or route["net"] is None for route in routes),
        }

    def _price(self, category, name):
        market, stale = self.prices.market(category)
        self.stale |= stale
        quote = market.get(name.casefold())
        return Decimal(quote["chaos"]) if quote else None

    def _boss(self, name, drops):
        rows = []
        for category, item, rate in drops:
            price = self._price(category, item)
            bounds = [Decimal(value) for value in rate.replace("<1", "0–1").split("–")]
            percent = sum(bounds) / len(bounds)
            rows.append({
                "name": item, "rate": rate, "price": price,
                "expected": price * percent / 100 if price is not None else None,
            })
        values = [row["expected"] for row in rows if row["expected"] is not None]
        visible = [row for row in rows if row["price"] is None or row["price"] >= Decimal("0.5")]
        visible.sort(key=lambda row: row["expected"] if row["expected"] is not None else -1, reverse=True)
        return {
            "name": name, "rows": visible, "total": sum(values) if values else None,
            "missing": len(rows) - len(values),
        }

    @staticmethod
    def _route(entry, cost, exit_label, bosses, sale=0):
        proceeds = [boss["total"] for boss in bosses] + [sale]
        gross = sum(proceeds) if None not in proceeds else None
        net = gross - cost if gross is not None and cost else None
        return {
            "entry": entry, "exit": exit_label, "cost": cost, "gross": gross, "net": net,
            "return_percent": net * 100 / cost if net is not None else None,
            "missing": sum(boss["missing"] for boss in bosses),
        }
