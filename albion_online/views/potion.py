from urllib.parse import urlencode

from django.contrib import messages
from django.http import HttpResponse, HttpResponseNotFound, JsonResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse

from albion_online.constants.city import City
from albion_online.constants.potion import POTION_DETAIL_KEY, POTION_RECIPE_DEFINITION
from albion_online.models import Object, PriceRefreshJob
from albion_online.services.market_summary_querysets import build_market_summary_object_queryset
from albion_online.services.potion_market_summary import PotionMarketSummaryService
from albion_online.tasks import refresh_price_job


ALL_CITY_FILTER = "all"
DEFAULT_CITY_FILTER = City.FORT_STERLING


def _build_city_filter_options():
    return [
        {"value": ALL_CITY_FILTER, "label": "All"},
        *[{"value": city, "label": city_label} for city, city_label in City.choices],
    ]


def _build_selected_city_filter(request):
    selected_city_filter = request.GET.get("city", DEFAULT_CITY_FILTER)
    if selected_city_filter == ALL_CITY_FILTER:
        return ALL_CITY_FILTER
    if selected_city_filter in City.values:
        return selected_city_filter
    return DEFAULT_CITY_FILTER


def _build_query_string(**query_params):
    filtered_query_params = {key: value for key, value in query_params.items() if value not in (None, "")}
    return urlencode(filtered_query_params)


def _build_potion_objects():
    return build_market_summary_object_queryset(
        Object.objects.filter(**POTION_RECIPE_DEFINITION["config"]["output_filter"])
    )


def _build_potion_row():
    potion_object = _build_potion_objects().first()
    if potion_object is None:
        return None
    return PotionMarketSummaryService().build_rows([potion_object])[0]


def _queue_price_refresh_job(request, selected_city_filter):
    price_refresh_job = PriceRefreshJob.objects.create(
        kind=PriceRefreshJob.Kind.POTION,
        context={"city": selected_city_filter},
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
    selected_city_filter = query_params.get("city", DEFAULT_CITY_FILTER)
    price_refresh_job = _queue_price_refresh_job(request, selected_city_filter)
    query_string = _build_query_string(**{**query_params, "refresh_job_id": price_refresh_job.id})
    redirect_url = reverse(redirect_url_name)
    if query_string:
        return redirect(f"{redirect_url}?{query_string}")
    return redirect(redirect_url)


def potion(request):
    selected_city_filter = _build_selected_city_filter(request)
    if request.method == "POST":
        return _refresh_prices_and_redirect(
            request,
            "albion_online:potion",
            city=selected_city_filter,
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
            kind=PriceRefreshJob.Kind.POTION,
        ).first()

    potion_row = _build_potion_row()
    return render(
        request,
        "albion_online/potion.html",
        {
            "city_filter_options": _build_city_filter_options(),
            "detail_panel_url": reverse("albion_online:potion_detail_panel"),
            "potion_row": potion_row,
            "selected_city_filter": selected_city_filter,
            "price_refresh_job": price_refresh_job,
            "price_refresh_job_status_url": (
                reverse("albion_online:price_refresh_job_status", kwargs={"job_id": refresh_job_id_int})
                if refresh_job_id_int is not None
                else None
            ),
        },
    )


def potion_detail_panel(request):
    detail_key = request.GET.get("detail_key")
    if detail_key != POTION_DETAIL_KEY:
        return HttpResponseNotFound("Detail not found.")

    selected_city_filter = request.GET.get("city", ALL_CITY_FILTER)
    if selected_city_filter != ALL_CITY_FILTER and selected_city_filter not in City.values:
        selected_city_filter = ALL_CITY_FILTER

    potion_object = _build_potion_objects().first()
    if potion_object is None:
        return HttpResponseNotFound("Detail not found.")

    detail_row = PotionMarketSummaryService().build_detail_row(potion_object)
    detail_html = render_to_string(
        "albion_online/potion_detail_group.html",
        {
            "potion_row": detail_row,
            "selected_city_filter": selected_city_filter,
        },
        request=request,
    )
    return HttpResponse(detail_html)
