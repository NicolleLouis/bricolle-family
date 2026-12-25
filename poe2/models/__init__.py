from django.conf import settings
from django.contrib import admin
from django.db import models


class TitledEntry(models.Model):
    title = models.CharField("Title", max_length=200)

    class Meta:
        abstract = True
        ordering = ["title"]

    def __str__(self):
        return self.title


class Reference(TitledEntry):
    class Category(models.TextChoices):
        GENERAL = "general", "General"
        BUILD = "build", "Build guides"
        TRADE = "trade", "Trade links"

    description = models.TextField("Description", blank=True)
    category = models.CharField("Category", max_length=10, choices=Category.choices)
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


class MassiveMittsPrices(models.Model):
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    item_level = models.PositiveSmallIntegerField("Item level", default=80)
    base = models.DecimalField("Base", max_digits=12, decimal_places=4)
    sale = models.DecimalField("+2 Melee Skills sale price", max_digits=12, decimal_places=4)
    armour_sale = models.PositiveIntegerField("T1 Armour combo sale price", null=True, blank=True)
    currencies = (("chaos", "Chaos"), ("exalted", "Exalted"), ("divine", "Divine"))
    base_currency = models.CharField("Purchase currency", max_length=7, choices=currencies, default="chaos")
    rare_sale = models.PositiveIntegerField("Unfractured Rare sale price", null=True, blank=True)
    rare_currency = models.CharField("Rare sale currency", max_length=7, choices=currencies, default="chaos")
    fractured_sale = models.PositiveIntegerField("Fractured +2 Melee Skills sale price", default=40)
    fractured_currency = models.CharField("Fractured sale currency", max_length=7, choices=currencies, default="divine")
    resistance_sale = models.PositiveIntegerField("T2 Resistance combo sale price", default=4)
    resistance_currency = models.CharField("Resistance combo currency", max_length=7, choices=currencies, default="chaos")
    armour_currency = models.CharField("Armour combo currency", max_length=7, choices=currencies, default="chaos")
    sale_currency = models.CharField("Sale currency", max_length=7, choices=currencies, default="chaos")
    updated_at = models.DateTimeField(auto_now=True)


@admin.register(MassiveMittsPrices)
class MassiveMittsPricesAdmin(admin.ModelAdmin):
    list_display = ("owner", "item_level", "base", "base_currency", "sale", "sale_currency", "armour_sale", "armour_currency",
                    "resistance_sale", "resistance_currency",
                    "rare_sale", "rare_currency", "fractured_sale", "fractured_currency", "updated_at")


class SirenscalePrices(models.Model):
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    item_level = models.PositiveSmallIntegerField("Item level", default=80)
    currencies = MassiveMittsPrices.currencies
    base = models.DecimalField("Normal base", max_digits=12, decimal_places=4)
    base_currency = models.CharField(max_length=7, choices=currencies, default="chaos")
    resistance = models.DecimalField("Resistance sale", max_digits=12, decimal_places=4)
    resistance_currency = models.CharField(max_length=7, choices=currencies, default="chaos")
    critical = models.DecimalField("Critical Hit Chance sale", max_digits=12, decimal_places=4)
    critical_currency = models.CharField(max_length=7, choices=currencies, default="chaos")
    updated_at = models.DateTimeField(auto_now=True)


@admin.register(SirenscalePrices)
class SirenscalePricesAdmin(admin.ModelAdmin):
    list_display = ("owner", "item_level", "updated_at")


class SkillAmuletPrices(models.Model):
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    item_level = models.PositiveSmallIntegerField(default=80)
    base = models.DecimalField(max_digits=12, decimal_places=4)
    sale = models.DecimalField(max_digits=12, decimal_places=4)
    base_currency = models.CharField(max_length=7, choices=MassiveMittsPrices.currencies, default="chaos")
    sale_currency = models.CharField(max_length=7, choices=MassiveMittsPrices.currencies, default="chaos")
    updated_at = models.DateTimeField(auto_now=True)


@admin.register(SkillAmuletPrices)
class SkillAmuletPricesAdmin(admin.ModelAdmin):
    list_display = ("owner", "item_level", "updated_at")


class SavedGuidePrice(models.Model):
    currencies = (("exalted", "Exalted Orb"), ("chaos", "Chaos Orb"), ("divine", "Divine Orb"))
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    guide = models.CharField(max_length=100)
    name = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=16, decimal_places=8)
    currency = models.CharField(max_length=7, choices=currencies)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["owner", "guide", "name"], name="unique_guide_price_per_owner"),
        ]


@admin.register(SavedGuidePrice)
class SavedGuidePriceAdmin(admin.ModelAdmin):
    list_display = ("owner", "guide", "name", "amount", "currency", "updated_at")


class ChronalSceptrePrices(models.Model):
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    item_level = models.PositiveSmallIntegerField(default=82)
    base = models.DecimalField("Normal base", max_digits=12, decimal_places=4)
    base_currency = models.CharField(max_length=7, choices=SavedGuidePrice.currencies, default="chaos")
    damage_two = models.DecimalField("T2 Damage", max_digits=12, decimal_places=4)
    damage_two_currency = models.CharField(max_length=7, choices=SavedGuidePrice.currencies, default="chaos")
    damage_one = models.DecimalField("T1 Damage", max_digits=12, decimal_places=4)
    damage_one_currency = models.CharField(max_length=7, choices=SavedGuidePrice.currencies, default="chaos")
    paired_two = models.DecimalField("T2 Damage + useful suffix", max_digits=12, decimal_places=4)
    paired_two_currency = models.CharField(max_length=7, choices=SavedGuidePrice.currencies, default="chaos")
    paired_one = models.DecimalField("T1 Damage + useful suffix", max_digits=12, decimal_places=4)
    paired_one_currency = models.CharField(max_length=7, choices=SavedGuidePrice.currencies, default="chaos")
    premium_two = models.DecimalField("T2 Damage + T1/T2 suffix", max_digits=12, decimal_places=4, blank=True, null=True)
    premium_two_currency = models.CharField(max_length=7, choices=SavedGuidePrice.currencies, default="divine")
    premium_one = models.DecimalField("T1 Damage + T1/T2 suffix", max_digits=12, decimal_places=4, blank=True, null=True)
    premium_one_currency = models.CharField(max_length=7, choices=SavedGuidePrice.currencies, default="divine")
    recovery = models.DecimalField("Recovery sale", max_digits=12, decimal_places=4)
    recovery_currency = models.CharField(max_length=7, choices=SavedGuidePrice.currencies, default="chaos")
    updated_at = models.DateTimeField(auto_now=True)


@admin.register(ChronalSceptrePrices)
class ChronalSceptrePricesAdmin(admin.ModelAdmin):
    list_display = ("owner", "item_level", "updated_at")
