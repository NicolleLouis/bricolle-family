import json

from django.shortcuts import render

from albion_online.constants.object_type import ObjectType, RESOURCE_TYPES
from albion_online.forms import DailyCraftForm
from albion_online.services.daily_craft_draft_service import DailyCraftDraftService
from albion_online.services.daily_craft_resource_price_suggestion_service import (
    DailyCraftResourcePriceSuggestionService,
)
from albion_online.services.daily_craft_profitability import DailyCraftProfitabilityService


DEFAULT_RESOURCE_COUNT = 1
ENCHANTMENT_TIERS = range(5)
RESOURCE_TYPE_OPTIONS = tuple(choice for choice in ObjectType.choices if choice[0] in RESOURCE_TYPES)


def daily_craft(request):
    draft_service = DailyCraftDraftService()
    price_suggestion_service = DailyCraftResourcePriceSuggestionService()
    resource_price_suggestions = price_suggestion_service.build_t4_price_suggestions_by_resource_type()
    form = DailyCraftForm(request.POST or None, resource_price_suggestions=resource_price_suggestions)
    if request.method == "POST":
        raw_payload = _build_payload_from_request(request)
        is_valid = form.is_valid()
        if is_valid:
            payload = form.cleaned_data["payload"]
            draft_service.purge_expired()
            draft_service.save_current_draft(request.user, payload)
            tier_rows = DailyCraftProfitabilityService().build_rows(payload)
        else:
            payload = _normalize_payload(raw_payload)
            payload = _apply_price_suggestions(payload, resource_price_suggestions)
            tier_rows = DailyCraftProfitabilityService().build_rows(payload)
    else:
        draft = draft_service.get_current_draft(request.user)
        payload = draft.payload if draft is not None else _build_default_payload()
        payload = _normalize_payload(payload)
        payload = _apply_price_suggestions(payload, resource_price_suggestions)
        tier_rows = DailyCraftProfitabilityService().build_rows(payload)
        form = DailyCraftForm(
            initial={"resource_count": payload["resource_count"], "rrr": payload["rrr"]},
            resource_price_suggestions=resource_price_suggestions,
        )
    return render(
        request,
        "albion_online/daily_craft.html",
        {
            "form": form,
            "resource_count": payload["resource_count"],
            "rrr": payload["rrr"],
            "resource_type_options": RESOURCE_TYPE_OPTIONS,
            "resource_price_suggestions_json": json.dumps(resource_price_suggestions),
            "resource_rows": _build_resource_rows(payload["resources"], resource_price_suggestions),
            "tier_rows": tier_rows,
        },
    )


def _build_default_payload(resource_count=DEFAULT_RESOURCE_COUNT):
    return {
        "resource_count": resource_count,
        "rrr": 0,
        "resources": [_build_empty_resource() for _index in range(resource_count)],
    }


def _build_empty_resource():
    return {
        "quantity": None,
        "prices_by_enchantment": {str(tier): None for tier in ENCHANTMENT_TIERS},
    }


def _build_payload_from_request(request):
    resource_count = _parse_non_negative_int(request.POST.get("resource_count"), DEFAULT_RESOURCE_COUNT)
    rrr = _parse_non_negative_int(request.POST.get("rrr"), 0)
    resources = []
    for resource_index in range(resource_count):
        resource_type = request.POST.get(f"resource_{resource_index}_type") or None
        prices_by_enchantment = {}
        for tier in ENCHANTMENT_TIERS:
            price_key = f"resource_{resource_index}_price_{tier}"
            prices_by_enchantment[str(tier)] = _parse_optional_int(request.POST.get(price_key))
        resources.append(
            {
                **({"resource_type": resource_type} if resource_type is not None else {}),
                "quantity": _parse_optional_int(request.POST.get(f"resource_{resource_index}_quantity")),
                "prices_by_enchantment": prices_by_enchantment,
            }
        )
    return {
        "resource_count": resource_count,
        "rrr": rrr,
        "resources": resources,
    }


def _normalize_payload(payload):
    normalized_resources = []
    for resource in payload.get("resources") or []:
        prices_by_enchantment = resource.get("prices_by_enchantment") or {}
        normalized_resources.append(
            {
                **(
                    {"resource_type": resource.get("resource_type")}
                    if resource.get("resource_type") is not None
                    else {}
                ),
                "quantity": _parse_optional_int(resource.get("quantity")),
                "prices_by_enchantment": {
                    str(tier): _parse_optional_int(prices_by_enchantment.get(str(tier)))
                    for tier in ENCHANTMENT_TIERS
                },
            }
        )

    if not normalized_resources:
        return _build_default_payload()

    resource_count = payload.get("resource_count")
    if not isinstance(resource_count, int) or resource_count < 0:
        resource_count = len(normalized_resources)
    if resource_count != len(normalized_resources):
        resource_count = len(normalized_resources)

    return {
        "resource_count": resource_count,
        "rrr": _parse_optional_int(payload.get("rrr"), 0) or 0,
        "resources": normalized_resources,
    }


def _apply_price_suggestions(payload, resource_price_suggestions):
    enriched_resources = []
    for resource in payload["resources"]:
        resource_type = resource.get("resource_type")
        suggested_prices_by_enchantment = resource_price_suggestions.get(resource_type, {})
        prices_by_enchantment = {}
        for tier in ENCHANTMENT_TIERS:
            tier_key = str(tier)
            price = resource["prices_by_enchantment"].get(tier_key)
            if price is None:
                price = suggested_prices_by_enchantment.get(tier_key)
            prices_by_enchantment[tier_key] = price
        enriched_resources.append(
            {
                **({"resource_type": resource_type} if resource_type is not None else {}),
                "quantity": resource.get("quantity"),
                "prices_by_enchantment": prices_by_enchantment,
            }
        )

    payload["resources"] = enriched_resources
    return payload


def _parse_non_negative_int(value, default):
    parsed_value = _parse_optional_int(value, default)
    if parsed_value is None or parsed_value < 0:
        return default
    return parsed_value


def _parse_optional_int(value, default=None):
    if value in (None, ""):
        return default
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def _build_resource_rows(resources, resource_price_suggestions):
    resource_rows = []
    for resource in resources:
        resource_type = resource.get("resource_type")
        prices_by_enchantment = resource.get("prices_by_enchantment") or {}
        resource_rows.append(
            {
                "resource_type": resource_type,
                "resource_type_label": dict(ObjectType.choices).get(resource_type, ""),
                "quantity": resource.get("quantity"),
                "price_values": [prices_by_enchantment.get(str(tier)) for tier in ENCHANTMENT_TIERS],
                "suggested_prices_by_enchantment": resource_price_suggestions.get(resource_type, {}),
                "suggested_prices_json": json.dumps(resource_price_suggestions.get(resource_type, {})),
            }
        )
    return resource_rows
