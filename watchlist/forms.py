from django import forms

from watchlist.models import Entry


class EntryForm(forms.ModelForm):
    class Meta:
        model = Entry
        fields = ("title", "kind")
        widgets = {
            "title": forms.TextInput(attrs={
                "class": "form-control form-control-lg",
                "placeholder": "Un titre à découvrir…",
                "autocomplete": "off",
            }),
            "kind": forms.Select(attrs={"class": "form-select form-select-lg"}),
        }
