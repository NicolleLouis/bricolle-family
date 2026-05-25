from urllib.parse import urlencode

from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET

from albion_online.constants.city import City
from albion_online.models import PriceRefreshJob
from albion_online.services.artifact_salvage_market_summary import (
    ArtifactSalvageMarketSummaryService,
)
from albion_online.services.artifact_salvage_price_refresh import (
    ArtifactSalvagePriceRefreshService,
)
from albion_online.tasks import refresh_price_job


DEFAULT_CITY_FILTER = City.FORT_STERLING


def _build_city_filter_options():
    return [{"value": city, "label": city_label} for city, city_label in City.choices]


def _build_selected_city_filter(request):
    selected_city_filter = request.GET.get("city", DEFAULT_CITY_FILTER)
    if selected_city_filter in City.values:
        return selected_city_filter
    return DEFAULT_CITY_FILTER


def _build_query_string(**query_params):
    filtered_query_params = {key: value for key, value in query_params.items() if value not in (None, "")}
    return urlencode(filtered_query_params)


def _build_sections(selected_city_filter):
    return ArtifactSalvageMarketSummaryService().build_sections(selected_city_filter)


def _queue_price_refresh_job(request, selected_city_filter):
    price_refresh_job = PriceRefreshJob.objects.create(
        kind=PriceRefreshJob.Kind.ARTIFACT_SALVAGE,
        context={"city": selected_city_filter},
    )
    refresh_price_job.delay(price_refresh_job_id=price_refresh_job.id)
    messages.success(request, "Le refresh des prix a ete lance en asynchrone.")
    return price_refresh_job


def _refresh_prices_and_redirect(request, redirect_url_name, **query_params):
    selected_city_filter = query_params.get("city", DEFAULT_CITY_FILTER)
    price_refresh_job = _queue_price_refresh_job(request, selected_city_filter)
    query_string = _build_query_string(**{**query_params, "refresh_job_id": price_refresh_job.id})
    redirect_url = reverse(redirect_url_name)
    if query_string:
        return redirect(f"{redirect_url}?{query_string}")
    return redirect(redirect_url)


def artifact_salvage(request):
    selected_city_filter = _build_selected_city_filter(request)
    if request.method == "POST":
        return _refresh_prices_and_redirect(
            request,
            "albion_online:artifact_salvage",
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
            kind=PriceRefreshJob.Kind.ARTIFACT_SALVAGE,
        ).first()

    sections = _build_sections(selected_city_filter)
    return render(
        request,
        "albion_online/artifact_salvage.html",
        {
            "city_filter_options": _build_city_filter_options(),
            "price_refresh_job": price_refresh_job,
            "price_refresh_job_status_url": (
                reverse("albion_online:price_refresh_job_status", kwargs={"job_id": refresh_job_id_int})
                if refresh_job_id_int is not None
                else None
            ),
            "selected_city_filter": selected_city_filter,
            "sections": sections,
        },
    )


@require_GET
def artifact_salvage_refresh_targets(request):
    # Temporary debug endpoint to inspect the exact objects sent to AODP.
    return JsonResponse(ArtifactSalvagePriceRefreshService().describe_refresh_targets())
