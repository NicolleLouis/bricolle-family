from collections import defaultdict
from decimal import Decimal
from math import ceil

from poe2.services.profit_batch import ProfitBatch


class SceptreStrategy:
    labels = {
        "damage_one": ("T1 Damage · 105–119%", "Price by suffix tier. On a miss, sell at the T1 Damage price."),
        "damage_two": ("T2 Damage · 90–104%", "Price by suffix tier. On a miss, sell at the T2 Damage price."),
        "alternative": ("Recovery prefix", "Sell only with a strong suffix. Discard misses."),
        "strong": ("Strong suffix · meets minimum", "Sell with Damage or a recovery prefix. Discard misses."),
        "other": ("Useful suffix · below minimum", "Sell only with T1 or T2 Damage. Discard misses."),
    }

    def __init__(self, pools, transmutations, augmentations, amounts):
        self.pools = pools
        self.transmutations = transmutations
        self.augmentations = augmentations
        self.amounts = amounts

    def best(self):
        actions = {name: self._action(name) for name in self.labels}
        options = []
        for quality, price in self.transmutations.items():
            pool = self.pools[quality]
            weights = {**pool.prefix_targets, **pool.suffix_targets}
            steps = [dict(actions[name], chance=weight / pool.total)
                     for name, weight in weights.items() if weight]
            fixed = self.amounts["base"] + price
            profit = sum(step["chance"] * step["net"] for step in steps) - fixed
            cost = fixed + sum(step["chance"] * step["price"] for step in steps)
            options.append(dict(first=quality, steps=steps, fixed=fixed, profit=profit, cost=cost))
        best = max(options, key=lambda option: option["profit"])
        if best["profit"] > 0:
            best["batch"] = self._batch(best)
        return best

    def _action(self, name):
        label, after = self.labels[name]
        immediate = self.amounts.get(name, 0)
        choices = [dict(action="Sell now" if immediate else "Discard", price=0, net=immediate,
                        events=[(1, immediate)], after="Stop here.")]
        for quality, price in self.augmentations.items():
            events = self._events(name, self.pools[quality], price)
            net = sum(chance * payout for chance, payout in events)
            choices.append(dict(action=quality + " Augmentation", quality=quality, price=price,
                                events=events, net=net, after=after))
        best = max(choices, key=lambda choice: choice["net"])
        return dict(best, label=label, gain=best["net"] - immediate)

    def _events(self, name, pool, price):
        # Include the orb cost even when the second roll misses.
        if name.startswith("damage_"):
            strong = Decimal(pool.suffix_targets["strong"]) / pool.suffixes
            other = Decimal(pool.suffix_targets["other"]) / pool.suffixes
            return [
                (strong, self.amounts[name.replace("damage_", "premium_")] - price),
                (other, self.amounts[name.replace("damage_", "paired_")] - price),
                (1 - strong - other, self.amounts[name] - price),
            ]
        if name == "alternative":
            chance = Decimal(pool.suffix_targets["strong"]) / pool.suffixes
            return [(chance, self.amounts["recovery"] - price), (1 - chance, -price)]
        events = []
        for prefix, weight in pool.prefix_targets.items():
            if prefix == "alternative" and name != "strong":
                continue
            category = "premium_" if name == "strong" else "paired_"
            sale = "recovery" if prefix == "alternative" else prefix.replace("damage_", category)
            events.append((Decimal(weight) / pool.prefixes, self.amounts[sale] - price))
        events.append((1 - sum(chance for chance, payout in events), -price))
        return events

    @staticmethod
    def _batch(strategy):
        outcomes = defaultdict(Decimal)
        purchases = defaultdict(Decimal)
        for step in strategy["steps"]:
            for chance, payout in step["events"]:
                if payout and chance:
                    outcomes[payout] += step["chance"] * chance
            if "quality" in step:
                purchases[step["quality"]] += step["chance"]
        events = [(chance, payout) for payout, chance in outcomes.items()]
        size, probability = ProfitBatch.estimate(events, strategy["fixed"])
        if size:
            return {
                "size": size, "probability": probability * 100,
                "cost": size * strategy["cost"], "profit": size * strategy["profit"],
                "orbs": {quality: ceil(size * chance) for quality, chance in purchases.items()},
            }
