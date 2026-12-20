from django.conf import settings
from django.contrib import admin
from django.db import models


PRICE_HELP = (
    "Prix poe.ninja : [[Orb of Alchemy]] ou [[Orb of Alchemy|10|chaos]] "
    "(quantité, puis chaos, exalted ou divine). Par défaut, les trois équivalents. "
    "Hors Currency : [[Essences:Essence of Battle]] ou [[Fragments:An Audience with the King]]."
)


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


class FarmingGuide(TitledEntry):
    description = models.TextField("Idée de farm", help_text=PRICE_HELP)


@admin.register(FarmingGuide)
class FarmingGuideAdmin(admin.ModelAdmin):
    search_fields = ("title", "description")


class CraftGuide(TitledEntry):
    base = models.TextField("Base", help_text=PRICE_HELP)
    base_url = models.URLField("Trade de la base", max_length=2000, blank=True)
    target = models.TextField("Objet cible", help_text=PRICE_HELP)
    target_url = models.URLField("Trade de la cible", max_length=2000, blank=True)


class CraftStep(models.Model):
    guide = models.ForeignKey(CraftGuide, related_name="steps", on_delete=models.CASCADE)
    position = models.PositiveIntegerField("Ordre")
    instruction = models.TextField("Étape", help_text=PRICE_HELP)
    cost = models.CharField("Coût en ressources", max_length=250, help_text=PRICE_HELP)

    class Meta:
        ordering = ["position"]
        unique_together = ("guide", "position")

    def __str__(self):
        return f"{self.guide} · {self.position}"


class CraftStepInline(admin.StackedInline):
    model = CraftStep
    extra = 1


@admin.register(CraftGuide)
class CraftGuideAdmin(admin.ModelAdmin):
    inlines = [CraftStepInline]


@admin.register(CraftStep)
class CraftStepAdmin(admin.ModelAdmin):
    list_display = ("guide", "position", "cost")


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
