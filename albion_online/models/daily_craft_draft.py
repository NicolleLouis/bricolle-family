from django.conf import settings
from django.contrib import admin
from django.db import models
from django.utils import timezone


class DailyCraftDraft(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="albion_online_daily_craft_draft",
    )
    payload = models.JSONField(default=dict, blank=True)
    saved_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ("-saved_at", "user")

    def __str__(self):
        return f"{self.user} - {self.saved_at.isoformat()}"

    def save(self, *args, **kwargs):
        self.saved_at = timezone.now()
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            update_fields = set(update_fields)
            update_fields.add("saved_at")
            kwargs["update_fields"] = list(update_fields)
        super().save(*args, **kwargs)


@admin.register(DailyCraftDraft)
class DailyCraftDraftAdmin(admin.ModelAdmin):
    list_display = ("user", "saved_at")
    search_fields = ("user__username", "user__email")
    ordering = ("-saved_at",)
