from django import forms

from righteous_mind.models import GlobalResultRating
from righteous_mind.questions import ANSWER_CHOICES, QUESTIONS


class SurveyAnswerForm(forms.Form):
    question_number = forms.IntegerField(min_value=1, max_value=len(QUESTIONS), widget=forms.HiddenInput)
    answer = forms.TypedChoiceField(
        choices=ANSWER_CHOICES,
        coerce=int,
        widget=forms.RadioSelect,
        label="Montant minimum",
        error_messages={
            "required": "Choisissez une réponse pour continuer.",
            "invalid_choice": "Choisissez l’une des réponses proposées.",
        },
    )


class GlobalResultRatingForm(forms.Form):
    choice = forms.ChoiceField(choices=GlobalResultRating.Choice.choices)
