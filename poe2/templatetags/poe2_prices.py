from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.text import slugify

from poe2.services.aberration import AberrationBudget
from poe2.services.expedition import ExpeditionBudget
from poe2.services.logbook import LogbookBudget
from poe2.services.ritual import RitualBudget

register = template.Library()


@register.simple_tag(takes_context=True)
def price(context, resource, quantity=1, unit=None):
    suffix = f"|{unit}" if unit else ""
    return context["prices"].render(f"[[{resource}|{quantity}{suffix}]]")


@register.simple_tag(takes_context=True)
def expedition_budget(context):
    return ExpeditionBudget(context["prices"]).calculate()


@register.simple_tag(takes_context=True)
def logbook_budget(context):
    return LogbookBudget(context["prices"]).calculate()


@register.simple_tag(takes_context=True)
def aberration_budget(context):
    only_pinnacle = context["request"].GET.get("mode") == "only-pinnacle"
    return AberrationBudget(context["prices"]).calculate(only_pinnacle=only_pinnacle)


@register.simple_tag(takes_context=True)
def ritual_budget(context):
    return RitualBudget(context["prices"]).calculate()


@register.filter
def in_divines(amount, chaos_per_divine):
    if amount is None or amount == "" or not chaos_per_divine:
        return None
    return amount / chaos_per_divine


AMULET_ICONS = {
    "Perfect Regal Orb": "currencyupgrademagictorare",
    "Exalted Orb": "currencyaddmodtorare",
    "Greater Exalted Orb": "currencyaddmodtorare",
    "Perfect Exalted Orb": "currencyaddmodtorare",
    "Omen of Greater Exaltation": "voodooomens1yellow",
    "Omen of Sinistral Crystallisation": "omenonperfectessenceprefix",
    "Essence of the Breach": "breachessence",
    "Necrotic Catalyst": "breachcatalystnecrotic",
    "Omen of Sanctification": "omenondivinesanctify",
    "Divine Orb": "currencymodvalues",
}


@register.simple_tag
def item_icon(name, size=32):
    """Decorative icon beside an item label. New market entries can lack artwork."""
    filename = f"poe2/items/{slugify(name)}.webp"
    if name in AMULET_ICONS:
        filename = f"poe2/amulets/{AMULET_ICONS[name]}.webp"
    if not finders.find(filename):
        return ""
    return format_html(
        '<img src="{}" width="{}" height="{}" class="rounded bg-dark me-1 align-middle" alt="">',
        static(filename), size, size,
    )
