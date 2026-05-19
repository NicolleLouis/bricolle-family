from django.contrib import messages
from django.http import HttpResponseNotAllowed, HttpResponseNotFound
from django.shortcuts import redirect
from django.urls import reverse

from albion_online.constants.city import City
from albion_online.services.craft_profitability_done import (
    CraftProfitabilityDoneService,
)


def _build_selected_rows(request):
    selected_rows = request.POST.getlist("selected_rows")
    if selected_rows:
        parsed_selected_rows = []
        seen_selected_rows = set()
        for selected_row in selected_rows:
            if "|" not in selected_row:
                continue
            object_aodp_id, row_city = selected_row.split("|", 1)
            selected_row_key = (object_aodp_id, row_city)
            if object_aodp_id and row_city in City.values and selected_row_key not in seen_selected_rows:
                parsed_selected_rows.append(selected_row_key)
                seen_selected_rows.add(selected_row_key)
        return parsed_selected_rows

    object_aodp_id = request.POST.get("object_aodp_id")
    row_city = request.POST.get("row_city")
    if object_aodp_id and row_city in City.values:
        return [(object_aodp_id, row_city)]
    return []


def craft_profitability_mark_done(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    return_url = request.POST.get("return_url")
    selected_rows = _build_selected_rows(request)
    if not selected_rows:
        return HttpResponseNotFound("Missing profitability craft identifiers.")

    marked_count = CraftProfitabilityDoneService().mark_done_many(selected_rows)
    if marked_count == 0:
        return HttpResponseNotFound("Craft not found.")

    if marked_count == 1:
        messages.success(request, "Craft marked as done for 12 hours.")
    else:
        messages.success(request, f"{marked_count} crafts marked as done for 12 hours.")
    if return_url and return_url.startswith("/"):
        return redirect(return_url)
    return redirect(reverse("albion_online:home"))
