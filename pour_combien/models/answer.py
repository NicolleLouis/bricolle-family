from django.conf import settings
from django.contrib import admin
from django.core.validators import MinValueValidator
from django.db import models


class Answer(models.Model):
    question = models.ForeignKey(
        "pour_combien.Question", on_delete=models.CASCADE, related_name="answers"
    )
    participant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    amount = models.DecimalField(
        "montant en euros",
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text="Laisser vide pour « Pour rien au monde ».",
    )

    class Meta:
        verbose_name = "réponse"
        constraints = [
            models.UniqueConstraint(
                fields=("question", "participant"), name="pour_combien_unique_answer"
            ),
            models.CheckConstraint(
                check=models.Q(amount__gte=0) | models.Q(amount__isnull=True),
                name="pour_combien_valid_amount",
            ),
        ]

    def __str__(self):
        return f"{self.participant} · {self.question}"


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ("question", "participant", "amount")
    search_fields = ("question__text", "participant__username")
    list_select_related = ("question", "participant")
