from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST

from watchlist.forms import EntryForm
from watchlist.models import Entry
from watchlist.services.watchlist import WatchlistService


class HomeController:
    @staticmethod
    @login_required
    @require_GET
    def home(request):
        return HomeController._render(request, EntryForm(initial={"kind": "film"}))

    @staticmethod
    @login_required
    @require_POST
    def add(request):
        form = EntryForm(request.POST)
        if not form.is_valid():
            return HomeController._render(request, form, status=400)
        WatchlistService.add(request.user, **form.cleaned_data)
        messages.success(request, "Ajouté à votre liste !")
        return redirect("watchlist:home")

    @staticmethod
    @login_required
    @require_POST
    def delete(request, entry_id):
        try:
            WatchlistService.delete(request.user, entry_id)
        except Entry.DoesNotExist as error:
            raise Http404 from error
        messages.success(request, "Retiré de votre liste.")
        return redirect("watchlist:home")

    @staticmethod
    @login_required
    @require_POST
    def move(request, entry_id):
        try:
            WatchlistService.move(request.user, entry_id, request.POST.get("direction"))
        except ValueError:
            return HttpResponseBadRequest("Direction invalide")
        except Entry.DoesNotExist as error:
            raise Http404 from error
        return redirect("watchlist:home")

    @staticmethod
    def _render(request, form, status=200):
        return render(request, "watchlist/home.html", {
            "form": form,
            "entries": WatchlistService.entries(request.user),
        }, status=status)
