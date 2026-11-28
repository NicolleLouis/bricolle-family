from django.conf import settings
from django.contrib import admin
from django.db import models
from django.template.loader import render_to_string
from django.utils.safestring import mark_safe

from righteous_mind.questions import ANSWER_CHOICES, QUESTIONS, SCENARIO_PAIRS
from righteous_mind.services.moral_score import MoralScore


class SurveyResponse(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    answers = models.JSONField(default=list, blank=True)


@admin.register(SurveyResponse)
class SurveyResponseAdmin(admin.ModelAdmin):
    list_display = ("user", "progress", "total_score")
    list_select_related = ("user",)
    search_fields = ("user__username", "user__first_name", "user__last_name")
    readonly_fields = ("user", "progress", "total_score", "answer_details")
    fields = readonly_fields

    @admin.display(description="Progression")
    def progress(self, response):
        return f"{len(response.answers)} sur {len(QUESTIONS)}"

    @admin.display(description="Score global")
    def total_score(self, response):
        score = self._score(response)
        return f"{score.total:+d}" if score else "En cours"

    @admin.display(description="Détail des réponses")
    def answer_details(self, response):
        answers = dict(enumerate(response.answers))
        labels = dict(ANSWER_CHOICES)
        score = self._score(response)
        pair_count = len(SCENARIO_PAIRS)
        rows = [
            {
                "pair": pair,
                "first_answer": labels.get(answers.get(index), "Sans réponse"),
                "second_answer": labels.get(answers.get(index + pair_count), "Sans réponse"),
                "contribution": f"{score.contributions[index]:+d}" if score else "—",
            }
            for index, pair in enumerate(SCENARIO_PAIRS)
        ]
        return mark_safe(render_to_string("righteous_mind/admin_answer_details.html", {"rows": rows}))

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @staticmethod
    def _score(response):
        if len(response.answers) == len(QUESTIONS):
            return MoralScore.from_answers(response.answers)
        return None
