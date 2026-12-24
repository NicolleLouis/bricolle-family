from decimal import Decimal

from django import forms

from poe2.models import SavedGuidePrice


class PriceInput(forms.Form):
    amount = forms.DecimalField(
        min_value=0, max_digits=16, decimal_places=8,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "any"}),
    )
    currency = forms.ChoiceField(
        choices=SavedGuidePrice.currencies,
        initial="exalted", widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, parameters, *, name, label, owner=None, guide=None, submitted=False):
        self.last_saved = None
        key = {"owner": owner, "guide": guide, "name": name}
        personal = guide and owner and owner.is_authenticated
        record = SavedGuidePrice.objects.filter(**key).first() if personal else None
        if record:
            self.last_saved = record.updated_at
        data = None
        self.storage_key = key if personal else None
        if name in parameters or submitted:
            data = parameters.copy()
            data.setdefault(f"{name}_currency", "chaos")
        elif record:
            data = {name: format(record.amount.normalize(), "f"), f"{name}_currency": record.currency}
        super().__init__(data, prefix=name)
        self.fields["amount"].label = label

    def save(self):
        if not self.storage_key or not self.is_valid():
            return False
        record, _ = SavedGuidePrice.objects.update_or_create(**self.storage_key, defaults=self.cleaned_data)
        self.last_saved = record.updated_at
        return True

    def add_prefix(self, field_name):
        return self.prefix if field_name == "amount" else f"{self.prefix}_{field_name}"

    def in_chaos(self, prices):
        if not self.is_valid():
            return None, False
        currency = self.cleaned_data["currency"]
        amount = self.cleaned_data["amount"]
        if currency == "chaos" or not amount:
            return amount, False
        market, stale = prices.market("Currency")
        rate = market.get(f"{currency} orb", {}).get("chaos")
        return (amount * Decimal(rate) if rate else None), stale
