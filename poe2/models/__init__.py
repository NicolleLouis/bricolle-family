from django.conf import settings
from django.contrib import admin
from django.db import models


class TitledEntry(models.Model):
    title = models.CharField("Titre", max_length=200)

    class Meta:
        abstract = True
        ordering = ["title"]

    def __str__(self):
        return self.title


class Reference(TitledEntry):
    class Category(models.TextChoices):
        GENERAL = "general", "Général"
        BUILD = "build", "Build guides"
        TRADE = "trade", "Trade links"

    description = models.TextField("Description", blank=True)
    category = models.CharField("Catégorie", max_length=10, choices=Category.choices)
    url = models.URLField(max_length=2000)


@admin.register(Reference)
class ReferenceAdmin(admin.ModelAdmin):
    list_display = ("title", "category")
    list_filter = ("category",)


class Plan(TitledEntry):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    completed = models.BooleanField(default=False)


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "completed")


class MarketSnapshot(models.Model):
    market = models.CharField(max_length=150, primary_key=True)
    prices = models.JSONField()
    fetched_at = models.DateTimeField(auto_now=True)


@admin.register(MarketSnapshot)
class MarketSnapshotAdmin(admin.ModelAdmin):
    list_display = ("market", "fetched_at")
    readonly_fields = ("market", "prices", "fetched_at")

    def has_add_permission(self, request):
        return False
