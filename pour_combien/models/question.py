import re

from django.contrib import admin
from django.db import models


class Question(models.Model):
    text = models.CharField("question", max_length=1000)
    created_at = models.DateTimeField("date de création", auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-pk")

    @property
    def display_text(self):
        text = re.sub(r"^pour\s+combien\b\s*:?\s*", "", self.text.strip(), flags=re.IGNORECASE)
        text = re.sub(r"(?:\s*\?)+$", "", text)
        return f"Pour combien: {text} ?"

    def __str__(self):
        return self.text


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "created_at")
    search_fields = ("text",)
    readonly_fields = ("created_at",)
