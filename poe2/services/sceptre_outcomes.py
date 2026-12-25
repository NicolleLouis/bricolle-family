from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from django import forms
from django.db import transaction

from poe2.models import ChronalSceptrePrices, SavedGuidePrice
from poe2.services.chronal_sceptre import SceptreSearch
from poe2.services.profit_batch import ProfitBatch
from poe2.services.sceptre_odds import SceptreOdds


class RoundedPriceInput(forms.NumberInput):
    def format_value(self, value):
        if isinstance(value, Decimal):
            return str(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return super().format_value(value)


class OutcomePrices(forms.Form):
    guide = "chronal-sceptre-greater"

    def __init__(self, owner, names, data):
        super().__init__(data)
        self.records = SavedGuidePrice.objects.filter(owner=owner, guide=self.guide)
        self.owner = owner
        saved = {record.name: record for record in self.records}
        recovery = ChronalSceptrePrices.objects.filter(owner=owner, item_level__gte=82).first()
        self.from_recovery = bool(recovery and "recovery" not in saved)
        for name, label in names.items():
            record = saved.get(name)
            amount = record.amount if record else None
            currency = record.currency if record else "divine"
            if name == "recovery" and self.from_recovery:
                amount, currency = recovery.recovery, recovery.recovery_currency
            self.fields[name] = forms.DecimalField(
                label=label, min_value=0, decimal_places=8, max_digits=16, required=False, initial=amount,
                widget=RoundedPriceInput(attrs={"class": "form-control", "step": "any", "placeholder": "—"}),
            )
            self.fields[name + "_currency"] = forms.ChoiceField(
                choices=SavedGuidePrice.currencies, initial=currency, required=False,
                widget=forms.Select(attrs={"class": "form-select"}),
            )
        self.names = names

    def clean(self):
        cleaned = super().clean()
        for name in self.names:
            currency = name + "_currency"
            if cleaned.get(name) is not None and not cleaned.get(currency):
                self.add_error(currency, "Select a currency.")
        return cleaned

    @transaction.atomic
    def save(self):
        for name in self.names:
            if name not in self.data:
                continue
            # Saving another row must not replace a precise price with its rounded display.
            if self.data[name] == self.fields[name].widget.format_value(self[name].initial):
                if self.cleaned_data[name + "_currency"] == self[name + "_currency"].initial:
                    continue
            amount = self.cleaned_data[name]
            if amount is None:
                self.records.filter(name=name).delete()
            else:
                SavedGuidePrice.objects.update_or_create(
                    owner=self.owner, guide=self.guide, name=name,
                    defaults={"amount": amount, "currency": self.cleaned_data[name + "_currency"]},
                )

    def quote(self, name, market):
        amount = self[name].initial
        currency = self[name + "_currency"].initial
        if self.is_bound:
            amount = self.cleaned_data.get(name)
            currency = self.cleaned_data.get(name + "_currency")
        if amount is None or not currency:
            return None
        if not amount or currency == "chaos":
            return amount
        rate = market.get(currency + " orb", {}).get("chaos")
        return amount * Decimal(rate) if rate else None


class SceptreOutcomes:
    bases = {"recovery": "Recovery · T2 or better", "pure": "Pure T1"}

    @classmethod
    def calculate(cls, prices, owner, routes, data=None):
        distributions = {name: SceptreOdds.distributions(name == "pure") for name in cls.bases}
        buckets = sorted(set().union(*distributions["recovery"].values()), reverse=True)
        names = {counts: "sale_" + "".join(map(str, counts)) for counts in buckets}
        labels = {name: "(P1:{}, P2:{}, S1:{}, S2:{})".format(*counts) for counts, name in names.items()}
        if data is not None and data.get("action") == "clear_sales":
            SavedGuidePrice.objects.filter(owner=owner, guide=OutcomePrices.guide, name__in=labels).delete()
            return {"saved": True, "cleared": True}
        form = OutcomePrices(owner, {**cls.bases, **labels}, data)
        if form.is_valid():
            form.save()
            return {"saved": True}

        market, _ = prices.market("Currency")
        amounts = {name: form.quote(name, market) for name in form.names}
        search = SceptreSearch(prices.league)
        bases = [
            {"amount": form[name], "currency": form[name + "_currency"], "url": search.base(name == "pure")}
            for name in cls.bases
        ]
        comparisons = []
        for route in routes:
            options = [(route[key], label) for key, label in (("separate", "Two rolls"), ("double", "Omen"))
                       if route[key] is not None]
            cost, method = min(options, key=lambda option: option[0], default=(None, "—"))
            for base, label in cls.bases.items():
                distribution = distributions[base][route["finish"]]
                sales = [(Decimal(str(chance)), amounts[names[counts]]) for counts, chance in distribution.items()]
                result = cls._estimate(sales, amounts[base], cost)
                result["three_first"] = 100 * sum(
                    chance for counts, chance in distribution.items() if counts[0] + counts[2] >= 3
                )
                comparisons.append(dict(result, base=label, base_cost=amounts[base],
                                        finish=route["finish"], method=method))
        selected = {}
        for base, label in cls.bases.items():
            candidates = [row for row in comparisons if row["base"] == label]
            if candidates and all(row["complete"] and "profit" in row for row in candidates):
                selected[base] = max(candidates, key=lambda row: round(row["profit"], 8))
        best = None
        if len(selected) == len(cls.bases):
            best = max(selected.values(), key=lambda row: round(row["profit"], 8))
            if best["profit"] > 0:
                best["batch"] = cls._batch(best)

        rows = []
        for counts, name in names.items():
            row = {"label": labels[name], "url": search.outcome(counts), "amount": form[name],
                   "currency": form[name + "_currency"], "counts": counts, "odds": []}
            for base, scenarios in distributions.items():
                if base in selected:
                    chance = scenarios[selected[base]["finish"]].get(counts, 0) * 100
                    row["odds"].append((chance, chance))
                else:
                    chances = [scenario.get(counts, 0) * 100 for scenario in scenarios.values()]
                    row["odds"].append((min(chances), max(chances)))
            rows.append(row)

        return {
            "saved": False, "saved_sales": sum(form[name].initial is not None for name in labels),
            "base_inputs": bases, "outcomes": rows, "selected": selected,
            "comparisons": comparisons, "from_recovery": form.from_recovery, "best_route": best,
        }

    @staticmethod
    def _batch(route):
        sales = defaultdict(Decimal)
        for chance, price in route["sales"]:
            sales[price] += chance

        # Exact small batches avoid simulation noise near the 75% cutoff.
        totals = {Decimal(0): Decimal(1)}
        for size in range(1, 4):
            combined = defaultdict(Decimal)
            for total, mass in totals.items():
                for price, chance in sales.items():
                    combined[total + price] += mass * chance
            totals = combined
            probability = 100 * sum(mass for total, mass in totals.items() if total > size * route["cost"])
            if probability >= 75:
                break
        else:
            events = [(chance, price) for price, chance in sales.items() if price]
            size, fraction = ProfitBatch.estimate(events, route["cost"], minimum=4)
            if size is None:
                return None
            probability = 100 * fraction
        return {
            "size": size, "probability": probability,
            "cost": size * route["cost"], "profit": size * route["profit"],
        }

    @staticmethod
    def _estimate(sales, base, materials):
        mass = sum(chance for chance, price in sales)
        priced = [(chance / mass, price) for chance, price in sales if price is not None]
        coverage = sum(chance for chance, price in priced)
        revenue = sum(chance * price for chance, price in priced)
        result = dict(coverage=coverage * 100, revenue=revenue, complete=len(priced) == len(sales))
        if base is not None and materials is not None:
            cost = base + materials
            profit = round(revenue - cost, 12)
            result.update(sales=priced, cost=cost, profit=profit, roi=100 * profit / cost,
                          win=100 * sum(chance for chance, price in priced if price > cost))
        return result
