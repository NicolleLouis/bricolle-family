from decimal import ROUND_HALF_UP, Decimal

from django import forms


class BootsPrices(forms.Form):
    base = forms.DecimalField(label="Prix d’une base (chaos)", min_value=0, max_digits=16, decimal_places=8)
    sale = forms.DecimalField(label="Prix de vente du craft fini (divine)", min_value=0, max_digits=16, decimal_places=8)

    def __init__(self, data, quotes):
        super().__init__(data)
        for name, label in [
            ("essence", "Prix de l’essence (chaos)"),
            ("rate", "Prix de 1 divine (chaos)"),
        ]:
            if quotes[name] is None:
                self.fields[name] = forms.DecimalField(
                    label=label, min_value=Decimal("0.00000001"), max_digits=16, decimal_places=8
                )
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"
            field.widget.attrs["max"] = "99999999.99999999"


class HysteriaBoots:
    @staticmethod
    def calculate(prices, parameters):
        market, stale = prices.market("Essences")
        quotes = {}
        for name, item in [("essence", "essence of hysteria"), ("rate", "divine orb")]:
            price = market.get(item, {}).get("chaos")
            quotes[name] = Decimal(price) if price else None

        form = BootsPrices(parameters or None, quotes)
        context = {"form": form, "stale": stale, **quotes}
        if not form.is_valid():
            return context

        values = form.cleaned_data
        base = values["base"].to_integral_value(rounding=ROUND_HALF_UP)
        essence = (quotes["essence"] or values["essence"]).to_integral_value(rounding=ROUND_HALF_UP)
        cost = 3 * (base + essence)
        revenue = values["sale"] * (quotes["rate"] or values["rate"])
        profit = revenue - cost
        context.update(cost=cost, profit=profit)
        if cost:
            gain = 100 * profit / cost
            context["return_percent"] = gain
            if gain < 0:
                context.update(tone="danger", intensity=12 + int(-gain / 4))
            elif gain > 100:
                context.update(tone="success", intensity=24 + min(20, int((gain - 100) / 5)))
        return context
