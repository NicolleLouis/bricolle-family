from decimal import Decimal

from django import forms

from pour_combien.models import Answer, Question


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ("text",)
        widgets = {
            "text": forms.Textarea(attrs={
                "rows": 3,
                "class": "form-control",
                "aria-describedby": "question-prefix question-suffix",
            }),
        }


class EuroField(forms.DecimalField):
    def to_python(self, value):
        if isinstance(value, str):
            value = "".join(value.split()).replace(",", ".")
        return super().to_python(value)


class AnswerForm(forms.Form):
    quick_choices = (
        ("0", "Gratuit"),
        ("100", "100 €"),
        ("1000", "1 000 €"),
        ("10000", "10 000 €"),
        ("100000", "100 000 €"),
        ("1000000", "1 M€"),
        ("never", "Pour rien au monde"),
    )
    choice = forms.ChoiceField(
        choices=(("custom", "Montant libre"), *quick_choices),
        error_messages={"invalid_choice": "Choisissez une réponse proposée."},
    )
    amount = EuroField(
        label="Votre montant en euros",
        min_value=0,
        max_digits=Answer._meta.get_field("amount").max_digits,
        decimal_places=Answer._meta.get_field("amount").decimal_places,
        widget=forms.TextInput(attrs={"inputmode": "decimal"}),
        error_messages={
            "required": "Saisissez un montant en euros.",
            "invalid": "Saisissez un montant valide en euros.",
            "min_value": "Saisissez un montant positif ou nul.",
            "max_decimal_places": "Saisissez au maximum deux chiffres après la virgule.",
        },
    )

    def __init__(self, data=None):
        if data is not None:
            data = data.copy()
            if data.setdefault("choice", "custom") != "custom":
                data.pop("amount", None)
        super().__init__(data)
        if self.is_bound and self.data["choice"] != "custom":
            self.fields["amount"].required = False

    def clean(self):
        cleaned_data = super().clean()
        choice = cleaned_data.get("choice")
        if choice and choice != "custom":
            cleaned_data["amount"] = None if choice == "never" else Decimal(choice)
        return cleaned_data
