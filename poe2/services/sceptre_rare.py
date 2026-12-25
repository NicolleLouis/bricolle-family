from decimal import Decimal


class RareSceptre:
    finishes = (
        "Exalted Orb", "Greater Exalted Orb", "Perfect Exalted Orb",
        "Preserved Jawbone", "Ancient Jawbone",
    )
    exalt = "Greater Exalted Orb"
    double = "Omen of Greater Exaltation"
    protect = "Omen of Dextral Crystallisation"

    @classmethod
    def calculate(cls, prices, stage):
        perfect = stage == "perfect"
        essence = f"{stage.title()} Essence of Command"
        opening = "Perfect Regal Orb" if perfect else essence
        materials = {
            "Currency": ["Exalted Orb", cls.exalt, "Perfect Exalted Orb"],
            "Essences": [essence],
            "Ritual": [cls.double],
            "Abyss": ["Preserved Jawbone", "Ancient Jawbone"],
        }
        if perfect:
            materials["Currency"].append(opening)
            materials["Ritual"].append(cls.protect)

        costs = {}
        stale = False
        for category, names in materials.items():
            market, cached = prices.market(category)
            stale |= cached
            for name in names:
                value = market.get(name.casefold(), {}).get("chaos")
                costs[name] = Decimal(value) if value else None

        def total(*items):
            if all(costs[item] is not None for item in items):
                return sum(costs[item] for item in items)
            return None

        common = [opening, cls.exalt]
        if perfect:
            common.append(essence)
        rows = []
        for finish in cls.finishes:
            for protected in ([False, True] if perfect else [False]):
                items = [*common, finish]
                if protected:
                    items.append(cls.protect)
                rows.append({
                    "finish": finish, "protected": protected,
                    "separate": total(*items, cls.exalt), "double": total(*items, cls.double),
                })
        use_omen = costs[cls.double] is not None and costs[cls.exalt] is not None and costs[cls.double] < costs[cls.exalt]
        quantities = [(opening, 1)]
        if use_omen:
            quantities.append((cls.double, 1))
        quantities.append((cls.exalt, 1 if use_omen else 2))
        if perfect:
            quantities.append((essence, 1))
        return {
            "materials": [(name, count, costs[name] * count if costs[name] else None) for name, count in quantities],
            "subtotal": total(*common, cls.double if use_omen else cls.exalt),
            "finish_prices": [(name, costs[name]) for name in cls.finishes],
            "dextral_cost": costs.get(cls.protect),
            "uses_omen": use_omen,
            "rare_stage": stage, "perfect": perfect, "opening": opening,
            "costs": costs, "stale": stale, "routes": rows,
        }
