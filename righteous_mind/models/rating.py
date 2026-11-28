from django.contrib import admin
from django.db import models

from .response import SurveyResponse


class GlobalResultRating(models.Model):
    class Choice(models.TextChoices):
        TRUE = "true", "Vrai"
        FALSE = "false", "Faux"

    voter = models.OneToOneField(SurveyResponse, on_delete=models.CASCADE, related_name="global_result_rating")
    choice = models.CharField(max_length=5, choices=Choice.choices)


@admin.register(GlobalResultRating)
class GlobalResultRatingAdmin(admin.ModelAdmin):
    list_display = ("voter", "choice")
    list_select_related = ("voter__user",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
