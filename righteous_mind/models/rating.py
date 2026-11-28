from django.contrib import admin
from django.db import models

from .response import SurveyResponse


class ResultRating(models.Model):
    class Choice(models.TextChoices):
        TRUE = "true", "Vrai"
        PARTLY = "partly", "Semi-vrai"
        FALSE = "false", "Faux"

    voter = models.ForeignKey(SurveyResponse, on_delete=models.CASCADE, related_name="ratings_given")
    target = models.ForeignKey(SurveyResponse, on_delete=models.CASCADE, related_name="ratings_received")
    choice = models.CharField(max_length=6, choices=Choice.choices)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("voter", "target"), name="righteous_mind_unique_result_rating"),
        ]


@admin.register(ResultRating)
class ResultRatingAdmin(admin.ModelAdmin):
    list_display = ("voter", "target", "choice")
    list_select_related = ("voter__user", "target__user")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class GlobalResultRating(models.Model):
    class Choice(models.TextChoices):
        TRUE = "true", "Vrai"
        FALSE = "false", "Faux"

    voter = models.OneToOneField(SurveyResponse, on_delete=models.CASCADE, related_name="global_result_rating")
    choice = models.CharField(max_length=5, choices=Choice.choices)


@admin.register(GlobalResultRating)
class GlobalResultRatingAdmin(ResultRatingAdmin):
    list_display = ("voter", "choice")
    list_select_related = ("voter__user",)
