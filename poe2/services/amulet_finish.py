from decimal import Decimal
from math import ceil, log
from urllib.parse import quote

from django.db import transaction

from poe2.services.price_input import PriceInput


class AmuletFinish:
    # User-supplied Trade searches in base, hit, neutral, loss order.
    searches = (
        "H4sIAAAAAAAAA62T62rDMAyF30W_sxLb8i2vMsrwXHcYcim2M1aK3314hc1darbB8ivh8Oko0tEFYjJpjTBcYDklv8wwQHR2DeZ5dJC7Dz3C8HiBdD45GMDMB-jg6MfkQhH2ufvU5iXdaBfwBxjAT6fRW592pdiTJEowhcihg1czrq6YT-YNhgeSS7E7DCOKSoKUi7tQ3YNd1vkXXTBNJCpNkELLUytCsZdSQN7Xrn6G4drpT5burS5IiaC9lsgpfC_HcgcHH8vQDzAczRjd_3gyqjVD2SPbeBLsv8Z9S2nFJGquxQaSLYSh0lLRvt_-nGr6UCUEEwRpv4GQNyHSCyY4Z-oPULXuzRxEG_pMwMapOQiqJSKRBPUWok0IFVWccnUH4vluFPbV7q-peKq-q1drkntZwvnmxo21LsYlnHdmWkeXyqn78XWsltZd70vR3EEwwafbCpN58RZyzh1MPtqGeTSzTf7oS6wr-CPhxdMuIayn1JSDOTbE8rwDndk7kL8EAAA",
        "H4sIAAAAAAAAA62T62rDMAyF30W_sxLb8i2vMkrxEncYcim2U1qC332khc1ZErbB_iWI7xz5SJogRBPHANUEwyW6oYcKgq1Hb95aC6l41ANUrxPE-8VCBaZvoICza6P1c-GYis9aP8RFbQLXQAWuu7SudvEwi50kUYIpRA4FXE072tm8MzeoXkiaxTYYRhSVBCkXm1DeQz2M_S-6YJpIVJoghT1PrQjFUkoB6Zi7uh6qZ6c_WdpbLkiJoKWWyCl8l-OpgMaFOfQGqrNpg_0fT0a1ZihLZCtPguVX3EtKKyZRcy1WkNxDGCotFS3L9ePUrg9VQjBBkJYrCPkuRErBBOdM_QHKxr3KQexDnxuwctoNgmqJSCRBvYboLoSKKk652oB42lyFYzb751acsv_sszbRvg_-vrhxU9c2hMHfD6YbWxvnU3fttc2GVjzvS9FUgDfexaWCN95CSqmAzoV6xzuYvo7u7Oatztjoxweb0gekkAaGgQQAAA",
        "H4sIAAAAAAAAA62T62rDMAyF30W_sxLb8i2vMkrxEncYcim2U1qC332khc1ZErbB_iWI7xz5SJogRBPHANUEwyW6oYcKgq1Hb95aC6l41ANUrxPE-8VCBaZvoICza6P1c-GYis9aP8RFbQLXQAWuu7SudvEwi50kUYIpRA4FXE072tm8MzeoXkiaxTYYRhSVBCkXm1DeQz2M_S-6YJpIVJoghT1PrQjFUkoB6Zi7uh6qZ6c_WdpbLkiJoKWWyCl8l8NUQOPCHHoD1dm0wf6PJ6NaM5QlspUnwfIr7iWlFZOouRYrSO4hDJWWipbl-nFq14cqIZggSMt1InwXIqVggnOm_gBl417lIPahzw1YOe0GQbVEJJKgXkN0F0JFFadcbUA8ba7CMZv9cytO2X_2WZto3wd_X9y4qWsbwuDvB9ONrY3zqbv22mZDK573pWgqwBvv4lLBG28hpVRA50K94x1MX0d3dvNWZ2z044NN6QNEVM1QgQQAAA",
        "H4sIAAAAAAAAA62T62rDMAyF30W_sxLb8i2vMkrxEncYcim2U1qC332khc1ZErbB_iWI7xxZOpogRBPHANUEwyW6oYcKgq1Hb95aC6l41ANUrxPE-8VCBaZvoICza6P1c-GYis9aP8RFbQLXQAWuu7SudvEwi50kUYIpRA4FXE072tm8MzeoXkiaxTYYRhSVBCkXm1DeQz2M_S-6YJpIVJoghT1PrQjFUkoB6Zi7uh6qZ6c_WdpbLkiJoKWWyCl8l6OpgMaFeegNVGfTBvs_noxqzVCWyFaeBMuvcS8prZhEzbVYQXIPYai0VLQs149Tuz5UCcEEQVquIOS7ECkFE5wz9QcoW_dqDmIf-kzAyml3EFRLRCIJ6jVEdyFUVHHK1QbE02YUjtnun6k4Zf_ZZ22ifR_8fXHjpq5tCIO_H0w3tjbOp-7aa5strXjel5qz6Y13cangjbeQUiqgc6He8Q6mr6M7uznVGRv9-GBT-gDHxObLgQQAAA",
    )
    labels = {
        "base": "+3 Magic base", "hit": "+5 · Success", "neutral": "+4 · Neutral", "loss": "+2 · Loss",
    }
    # Nearest integer on +3, then floor after 34% quality. Multipliers
    # 78..83, 84..116 and 117..122 give 6, 33 and 6 rolls out of 45.
    weights = {"hit": 2, "neutral": 11, "loss": 2}
    batch_limit = 500
    materials = (
        ("Currency", "Perfect Regal Orb", 1),
        ("Ritual", "Omen of Sinistral Crystallisation", 1),
        ("Essences", "Essence of the Breach", 1),
        ("Breach", "Necrotic Catalyst", 34),
        ("Ritual", "Omen of Sanctification", 1),
        ("Currency", "Divine Orb", 1),
    )

    @classmethod
    def calculate(cls, prices, owner, data=None):
        forms = {
            name: PriceInput(data or {}, name=name, label=label, owner=owner,
                             guide="skill-amulets-finish", submitted=data is not None)
            for name, label in cls.labels.items()
        }
        if data is not None and all(form.is_valid() for form in forms.values()):
            with transaction.atomic():
                for form in forms.values():
                    form.save()
            return {"saved": True}

        result = cls._costs(prices)
        result.update(saved=False, finish=True, entries=[], batch_limit=cls.batch_limit)
        amounts = {}
        for (name, form), token in zip(forms.items(), cls.searches, strict=True):
            amount, stale = form.in_chaos(prices)
            result["stale"] |= stale
            amounts[name] = amount
            result["entries"].append({
                "form": form, "amount": amount, "chance": cls.weights.get(name, 0) * 100 / 15,
                "url": f"https://www.pathofexile.com/trade2/search/poe2/{quote(prices.league)}/{token}",
            })

        attempts = ceil(log(0.25) / log(13 / 15))
        result.update(attempts=attempts, hit_chance=100 * (1 - (13 / 15) ** attempts))
        if "materials_cost" in result and amounts["base"] is not None:
            cost = result["materials_cost"] + amounts["base"]
            result.update(cost=cost, budget=cost * attempts)
            if None not in amounts.values():
                revenue = sum(amounts[key] * weight for key, weight in cls.weights.items()) / 15
                profit = revenue - cost
                result.update(revenue=revenue, profit=profit, roi=100 * profit / cost,
                              batch_profit=profit * attempts,
                              profitable_batch=cls._profitable_batch(amounts, cost, profit))
        return result

    @classmethod
    def _costs(cls, prices):
        markets = {category: prices.market(category) for category in dict.fromkeys(row[0] for row in cls.materials)}

        def price(category, name):
            value = markets[category][0].get(name.casefold(), {}).get("chaos")
            return Decimal(value) if value else None

        rows = [(name, count, price(category, name)) for category, name, count in cls.materials]
        omen = price("Ritual", "Omen of Greater Exaltation")
        options = []
        for name in ("Greater Exalted Orb", "Perfect Exalted Orb"):
            orb = price("Currency", name)
            if orb:
                use_omen = omen is not None and omen < orb
                options.append((orb + (omen if use_omen else orb), name, use_omen, orb))
        result = {"chaos_per_divine": price("Currency", "Divine Orb"),
                  "stale": any(stale for _, stale in markets.values()), "options": options,
                  "incomplete": len(options) < 2 or omen is None}
        if options:
            _, name, use_omen, orb = min(options)
            rows.insert(1, (name, 1 if use_omen else 2, orb))
            if use_omen:
                rows.insert(2, ("Omen of Greater Exaltation", 1, omen))
            if all(unit for _, _, unit in rows):
                result["materials_cost"] = sum(count * unit for _, count, unit in rows)
        result["materials"] = [(name, count, unit, count * unit if unit else None) for name, count, unit in rows]
        return result

    @classmethod
    def _profitable_batch(cls, amounts, cost, profit):
        # Condition on k non-neutral results. Given k, hits and losses
        # are equally likely. Pascal rows count the possible orderings.
        low, high = sorted((amounts["hit"], amounts["loss"]))
        neutral = amounts["neutral"]
        if max(high, neutral) <= cost:
            return None
        tails = [[1]]
        orders = [1]
        for size in range(1, cls.batch_limit + 1):
            # tails[k][j] counts binary sequences with at least j higher sales.
            previous = tails[-1]
            tails.append([2 ** size] + [a + b for a, b in zip(previous, previous[1:] + [0])])
            orders = [11 * a + 2 * b for a, b in zip(orders + [0], [0] + orders)]
            winning = 0
            for count, weight in enumerate(orders):
                shortfall = size * cost - (size - count) * neutral - count * low
                if shortfall < 0:
                    winning += weight * 2 ** count
                elif shortfall < count * (high - low):
                    minimum = int(shortfall // (high - low)) + 1
                    winning += weight * tails[count][minimum]
            total = 15 ** size
            if 4 * winning >= 3 * total:
                return {"size": size, "chance": 100 * winning / total,
                        "budget": size * cost, "profit": size * profit}
        return None
