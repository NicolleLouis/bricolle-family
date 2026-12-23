from django import template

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
