from django.conf import settings
from django.contrib import admin
from django.db import models


class SurveyResponse(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    answers = models.JSONField(default=list, blank=True)


@admin.register(SurveyResponse)
class SurveyResponseAdmin(admin.ModelAdmin):
    exclude = ("answers",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
