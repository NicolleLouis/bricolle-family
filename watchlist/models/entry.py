from django.conf import settings
from django.contrib import admin
from django.db import models


class Entry(models.Model):
    class Kind(models.TextChoices):
        FILM = "film", "Film"
        SERIES = "series", "Série"
        BOOK = "book", "Livre"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField("Titre", max_length=250)
    kind = models.CharField("Type", max_length=10, choices=Kind.choices)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]
        indexes = [models.Index(fields=["owner", "position"])]
        verbose_name = "envie"

    def __str__(self):
        return self.title


@admin.register(Entry)
class EntryAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "owner", "position")
    list_filter = ("kind", "owner")
    search_fields = ("title", "owner__username")
