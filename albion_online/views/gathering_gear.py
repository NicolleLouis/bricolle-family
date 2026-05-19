from urllib.parse import urlencode

from django.contrib import messages
from django.core.cache import cache
from django.db.models import Q
from django.http import HttpResponse, HttpResponseNotFound, JsonResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse

from albion_online.constants.city import City
from albion_online.constants.gathering_gear import (
    GATHERING_GEAR_DEFAULT_CITY_FILTER,
    GATHERING_GEAR_DEFAULT_RESOURCE_FILTER,
    GATHERING_GEAR_RESOURCE_FILTER_OPTIONS,
    GATHERING_GEAR_RESOURCE_GROUPS,
    GATHERING_GEAR_RESOURCE_GROUPS_BY_KEY,
    GATHERING_GEAR_VARIANT_COLUMNS,
)
from albion_online.models import Object, PriceRefreshJob
from albion_online.services.gathering_gear_market_summary import (
    GatheringGearMarketSummaryService,
)
from albion_online.services.market_summary_querysets import (
    build_market_summary_object_queryset,
)
from albion_online.services.gathering_gear_profitability import (
    GatheringGearProfitabilityService,
)
from albion_online.services.craft_profitability_done import (
    CraftProfitabilityDoneService,
)
from albion_online.tasks import refresh_price_job
DEFAULT_MINIMUM_PERCENTAGE_FILTER = 20.0
DEFAULT_SORT_BY_FILTER = "percentage"
ALL_CITY_FILTER = "all"
ALL_RESOURCE_FILTER = "all"
DEFAULT_CITY_FILTER = GATHERING_GEAR_DEFAULT_CITY_FILTER
SORT_BY_OPTIONS = (
    {"value": "percentage", "label": "Profit %"},
    {"value": "flat", "label": "Flat amount"},
)
CACHE_VERSION_KEY = "albion_online:gathering_gear:version"
CACHE_PAYLOAD_VERSION = "v3"
CACHED_GEAR_ROWS_KEY = f"albion_online:gathering_gear:gear_rows:{{version}}:{CACHE_PAYLOAD_VERSION}:{{resource}}"
CACHED_PROFITABLE_ROWS_KEY = (
    f"albion_online:gathering_gear:profitable_rows:{{version}}:{CACHE_PAYLOAD_VERSION}:{{resource}}:{{city}}:{{min_percentage}}:{{min_flat}}:{{sort}}:{{done_signature}}"
)
CACHED_DETAIL_GROUP_KEY = f"albion_online:gathering_gear:detail_group:{{version}}:{CACHE_PAYLOAD_VERSION}:{{detail_key}}:{{city}}"


def _build_gathering_gear_rows(selected_resource_filter):
    selected_resource_groups = _build_selected_resource_groups(selected_resource_filter)
    gathering_gear_objects = _build_gathering_gear_objects(selected_resource_groups)
    gear_rows = GatheringGearMarketSummaryService().build_rows(gathering_gear_objects)
    return gear_rows


def _build_gathering_gear_objects(selected_resource_groups):
    gear_filter = Q()
    for resource_group in selected_resource_groups:
        gear_filter |= Q(aodp_id__contains=resource_group["aodp_id_fragment"])

    return build_market_summary_object_queryset(Object.objects.filter(gear_filter, tier__gte=4))


def _build_selected_resource_groups(selected_resource_filter):
    if selected_resource_filter == ALL_RESOURCE_FILTER:
        return GATHERING_GEAR_RESOURCE_GROUPS
    resource_group = GATHERING_GEAR_RESOURCE_GROUPS_BY_KEY.get(selected_resource_filter)
    if resource_group is not None:
        return (resource_group,)
    return (GATHERING_GEAR_RESOURCE_GROUPS_BY_KEY[GATHERING_GEAR_DEFAULT_RESOURCE_FILTER],)


def _get_cache_version():
    cache_version = cache.get(CACHE_VERSION_KEY)
    if cache_version is None:
        cache_version = "initial"
        cache.set(CACHE_VERSION_KEY, cache_version, None)
    return cache_version


def _get_cached_gathering_gear_rows(selected_resource_filter):
    if selected_resource_filter == ALL_RESOURCE_FILTER:
        return _build_gathering_gear_rows(selected_resource_filter)
    cache_version = _get_cache_version()
    cache_key = CACHED_GEAR_ROWS_KEY.format(version=cache_version, resource=selected_resource_filter)
    gear_rows = cache.get(cache_key)
    if gear_rows is None:
        gear_rows = _build_gathering_gear_rows(selected_resource_filter)
        cache.set(cache_key, gear_rows, None)
    return gear_rows


def _get_cached_profitable_rows(
    gear_rows,
    selected_city_filter,
    selected_resource_filter,
    minimum_percentage_filter,
    minimum_flat_filter,
    selected_sort_by_filter,
    recently_done_keys,
    done_signature,
):
    cache_version = _get_cache_version()
    cache_key = CACHED_PROFITABLE_ROWS_KEY.format(
        version=cache_version,
        resource=selected_resource_filter,
        city=selected_city_filter,
        min_percentage=minimum_percentage_filter,
        min_flat=minimum_flat_filter,
        sort=selected_sort_by_filter,
        done_signature=done_signature,
    )
    profitable_rows = cache.get(cache_key)
    if profitable_rows is None:
        profitable_rows = GatheringGearProfitabilityService().build_rows(
            gear_rows,
            selected_city_filter=selected_city_filter,
            selected_gear_type_filter=selected_resource_filter,
            minimum_percentage=minimum_percentage_filter,
            minimum_flat=minimum_flat_filter,
            sort_by=selected_sort_by_filter,
            recently_done_keys=recently_done_keys,
        )
        cache.set(cache_key, profitable_rows, None)
    return profitable_rows


def _find_gear_type(aodp_id):
    for gear_type in GATHERING_GEAR_RESOURCE_GROUPS:
        if gear_type["aodp_id_fragment"] in aodp_id:
            return gear_type
    return {"key": "unknown", "label": "Unknown", "aodp_id_fragment": ""}


def _build_city_tables(gear_rows, selected_city_filter=DEFAULT_CITY_FILTER):
    table_rows_by_city = []
    notations = sorted(
        {gear_row["object"].tier_enchantment_notation for gear_row in gear_rows},
        key=_sort_notation,
    )
    rows_by_notation_and_type = {
        (gear_row["object"].tier_enchantment_notation, gear_row["object"].type_code): gear_row
        for gear_row in gear_rows
    }

    for city, city_label in _build_city_choices(selected_city_filter):
        rows = []
        for notation in notations:
            cells = []
            first_gear_row = None
            for variant_column in GATHERING_GEAR_VARIANT_COLUMNS:
                gear_row = rows_by_notation_and_type.get((notation, variant_column["object_type"]))
                city_summary = _find_city_summary(gear_row, city) if gear_row else None
                if gear_row is not None and first_gear_row is None:
                    first_gear_row = gear_row
                cells.append(
                    {
                        "gear_row": gear_row,
                        "variant_column": variant_column,
                        "city_summary": city_summary,
                    }
                )
            if first_gear_row is not None:
                detail_key = first_gear_row["detail_key"]
                detail_title = first_gear_row["object"].display_name
            else:
                detail_key = f"{selected_city_filter}:{notation}"
                detail_title = f"T{notation} Gathering Gear"
            rows.append(
                {
                    "notation": notation,
                    "display_notation": f"T{notation}",
                    "detail_key": detail_key,
                    "detail_title": detail_title,
                    "cells": cells,
                }
            )
        table_rows_by_city.append({"city": city, "label": city_label, "rows": rows})
    return table_rows_by_city


def _build_city_choices(selected_city_filter):
    if selected_city_filter == ALL_CITY_FILTER:
        return City.choices
    return [(city, city_label) for city, city_label in City.choices if city == selected_city_filter]


def _build_selected_city_filter(request):
    selected_city_filter = request.GET.get("city", DEFAULT_CITY_FILTER)
    if selected_city_filter == ALL_CITY_FILTER:
        return ALL_CITY_FILTER
    if selected_city_filter in City.values:
        return selected_city_filter
    return DEFAULT_CITY_FILTER


def _build_selected_resource_filter(request):
    selected_resource_filter = request.GET.get("resource", GATHERING_GEAR_DEFAULT_RESOURCE_FILTER)
    if selected_resource_filter == "stone":
        selected_resource_filter = "rock"
    if selected_resource_filter == ALL_RESOURCE_FILTER:
        return ALL_RESOURCE_FILTER
    if selected_resource_filter in GATHERING_GEAR_RESOURCE_GROUPS_BY_KEY:
        return selected_resource_filter
    return GATHERING_GEAR_DEFAULT_RESOURCE_FILTER


def _build_selected_resource_filter_for_profitability(_request):
    return ALL_RESOURCE_FILTER


def _build_resource_filter_options():
    return list(GATHERING_GEAR_RESOURCE_FILTER_OPTIONS)


def _build_city_filter_options():
    return [
        {"value": ALL_CITY_FILTER, "label": "All"},
        *[{"value": city, "label": city_label} for city, city_label in City.choices],
    ]


def _find_city_summary(gear_row, city):
    for city_summary in gear_row["city_summaries"]:
        if city_summary.city == city:
            return city_summary
    return None


def _sort_notation(notation):
    if notation is None:
        return (0, 0)
    tier, enchantment = notation.split(".")
    return (int(tier), int(enchantment))


def _build_minimum_percentage_filter(request):
    raw_value = request.GET.get("min_percentage", str(DEFAULT_MINIMUM_PERCENTAGE_FILTER))
    try:
        return float(raw_value.replace(",", "."))
    except (AttributeError, ValueError):
        return DEFAULT_MINIMUM_PERCENTAGE_FILTER


def _build_minimum_flat_filter(request):
    raw_value = request.GET.get("min_flat", "").strip()
    if not raw_value:
        return None
    try:
        return int(raw_value)
    except ValueError:
        return None


def _build_selected_sort_by_filter(request):
    selected_sort_by = request.GET.get("sort", DEFAULT_SORT_BY_FILTER)
    if selected_sort_by in {option["value"] for option in SORT_BY_OPTIONS}:
        return selected_sort_by
    return DEFAULT_SORT_BY_FILTER


def _build_query_string(**query_params):
    filtered_query_params = {key: value for key, value in query_params.items() if value not in (None, "")}
    return urlencode(filtered_query_params)


def _queue_price_refresh_job(request, selected_resource_filter):
    price_refresh_job = PriceRefreshJob.objects.create(
        kind=PriceRefreshJob.Kind.GATHERING_GEAR,
        context={"resource": selected_resource_filter},
    )
    refresh_price_job.delay(price_refresh_job_id=price_refresh_job.id)
    messages.success(request, "Le refresh des prix a ete lance en asynchrone.")
    return price_refresh_job


def _build_refresh_job_status_payload(price_refresh_job):
    return {
        "id": price_refresh_job.id,
        "kind": price_refresh_job.kind,
        "status": price_refresh_job.status,
        "refreshed_count": price_refresh_job.refreshed_count,
        "error_message": price_refresh_job.error_message,
        "finished_at": price_refresh_job.finished_at.isoformat() if price_refresh_job.finished_at else None,
    }


def _refresh_prices_and_redirect(request, redirect_url_name, **query_params):
    selected_resource_filter = query_params.get("resource", GATHERING_GEAR_DEFAULT_RESOURCE_FILTER)
    price_refresh_job = _queue_price_refresh_job(request, selected_resource_filter)
    query_string = _build_query_string(**{**query_params, "refresh_job_id": price_refresh_job.id})
    redirect_url = reverse(redirect_url_name)
    if query_string:
        return redirect(f"{redirect_url}?{query_string}")
    return redirect(redirect_url)


def gathering_gear(request):
    selected_city_filter = _build_selected_city_filter(request)
    selected_resource_filter = _build_selected_resource_filter(request)
    if request.method == "POST":
        return _refresh_prices_and_redirect(
            request,
            "albion_online:gathering_gear",
            city=selected_city_filter,
            resource=selected_resource_filter,
        )

    refresh_job_id = request.GET.get("refresh_job_id")
    refresh_job_id_int = None
    if refresh_job_id:
        try:
            refresh_job_id_int = int(refresh_job_id)
        except ValueError:
            refresh_job_id_int = None
    price_refresh_job = None
    if refresh_job_id_int is not None:
        price_refresh_job = PriceRefreshJob.objects.filter(
            id=refresh_job_id_int,
            kind=PriceRefreshJob.Kind.GATHERING_GEAR,
        ).first()

    gear_rows = _get_cached_gathering_gear_rows(selected_resource_filter)
    return render(
        request,
        "albion_online/gathering_gear.html",
        {
            "city_filter_options": _build_city_filter_options(),
            "resource_filter_options": _build_resource_filter_options(),
            "city_tables": _build_city_tables(gear_rows, selected_city_filter),
            "gear_rows": gear_rows,
            "gear_variant_columns": GATHERING_GEAR_VARIANT_COLUMNS,
            "selected_city_filter": selected_city_filter,
            "selected_resource_filter": selected_resource_filter,
            "selected_resource_label": (
                "All"
                if selected_resource_filter == ALL_RESOURCE_FILTER
                else GATHERING_GEAR_RESOURCE_GROUPS_BY_KEY[selected_resource_filter]["label"]
            ),
            "detail_panel_url": reverse("albion_online:gathering_gear_detail_panel"),
            "table_columns_count": len(GATHERING_GEAR_VARIANT_COLUMNS) + 1,
            "price_refresh_job": price_refresh_job,
            "price_refresh_job_status_url": (
                reverse("albion_online:price_refresh_job_status", kwargs={"job_id": refresh_job_id_int})
                if refresh_job_id_int is not None
                else None
            ),
        },
    )


def gathering_gear_profitability(request):
    selected_city_filter = _build_selected_city_filter(request)
    selected_resource_filter = _build_selected_resource_filter_for_profitability(request)
    minimum_percentage_filter = _build_minimum_percentage_filter(request)
    minimum_flat_filter = _build_minimum_flat_filter(request)
    selected_sort_by_filter = _build_selected_sort_by_filter(request)

    if request.method == "POST":
        return _refresh_prices_and_redirect(
            request,
            "albion_online:gathering_gear_profitability",
            city=selected_city_filter,
            resource=selected_resource_filter,
            min_percentage=minimum_percentage_filter,
            min_flat=minimum_flat_filter,
            sort=selected_sort_by_filter,
        )

    gear_rows = _get_cached_gathering_gear_rows(selected_resource_filter)
    selected_resource_groups = _build_selected_resource_groups(selected_resource_filter)
    selected_resource_objects = _build_gathering_gear_objects(selected_resource_groups)
    recently_done_keys, done_signature = CraftProfitabilityDoneService().build_recently_done_state(
        selected_resource_objects,
        selected_city_filter,
    )
    profitable_rows = _get_cached_profitable_rows(
        gear_rows,
        selected_city_filter,
        selected_resource_filter,
        minimum_percentage_filter,
        minimum_flat_filter,
        selected_sort_by_filter,
        recently_done_keys,
        done_signature,
    )
    return render(
        request,
        "albion_online/gathering_gear_profitability.html",
        {
            "city_filter_options": _build_city_filter_options(),
            "minimum_flat_filter": minimum_flat_filter,
            "minimum_percentage_filter": minimum_percentage_filter,
            "refresh_query_string": _build_query_string(
                city=selected_city_filter,
                resource=selected_resource_filter,
                min_percentage=minimum_percentage_filter,
                min_flat=minimum_flat_filter,
                sort=selected_sort_by_filter,
            ),
            "profitable_rows": profitable_rows,
            "detail_panel_url": reverse("albion_online:gathering_gear_detail_panel"),
            "selected_city_filter": selected_city_filter,
            "selected_resource_filter": selected_resource_filter,
            "selected_sort_by_filter": selected_sort_by_filter,
            "sort_by_options": SORT_BY_OPTIONS,
            "profitability_mark_done_url": reverse("albion_online:craft_profitability_mark_done"),
            "profitability_return_url": f"{reverse('albion_online:gathering_gear_profitability')}?{_build_query_string(city=selected_city_filter, min_percentage=minimum_percentage_filter, min_flat=minimum_flat_filter, sort=selected_sort_by_filter)}",
        },
    )


def gathering_gear_detail_panel(request):
    detail_key = request.GET.get("detail_key")
    if not detail_key:
        return HttpResponseNotFound("Missing detail key.")

    selected_city_filter = request.GET.get("city", ALL_CITY_FILTER)
    if selected_city_filter != ALL_CITY_FILTER and selected_city_filter not in City.values:
        selected_city_filter = ALL_CITY_FILTER

    cache_version = _get_cache_version()
    cache_key = CACHED_DETAIL_GROUP_KEY.format(
        version=cache_version,
        detail_key=detail_key,
        city=selected_city_filter,
    )
    cached_html = cache.get(cache_key)
    if cached_html is not None:
        return HttpResponse(cached_html)

    selected_resource_filter = detail_key.split(":", 1)[0]
    gear_rows = _get_cached_gathering_gear_rows(selected_resource_filter)
    gear_row = next((row for row in gear_rows if row["detail_key"] == detail_key), None)
    if gear_row is None:
        return HttpResponseNotFound("Detail not found.")

    detail_row = GatheringGearMarketSummaryService().build_detail_row(gear_row["object"])
    detail_html = render_to_string(
        "albion_online/gathering_gear_detail_group.html",
        {
            "gear_row": detail_row,
            "selected_city_filter": selected_city_filter,
        },
        request=request,
    )
    cache.set(cache_key, detail_html, None)
    return HttpResponse(detail_html)


def price_refresh_job_status(request, job_id):
    price_refresh_job = PriceRefreshJob.objects.filter(
        id=job_id,
        kind=PriceRefreshJob.Kind.GATHERING_GEAR,
    ).first()
    if price_refresh_job is None:
        return JsonResponse({"status": "not_found"}, status=404)
    return JsonResponse(_build_refresh_job_status_payload(price_refresh_job))
