from django.forms import modelform_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from django.http import Http404

from poe2 import guides
from poe2.models import Plan, Reference
from poe2.services.prices import GuidePrices


PlanForm = modelform_factory(Plan, fields=["title"])


class HomeController:
    @staticmethod
    def home(request):
        references = list(Reference.objects.all())
        groups = [
            (category, [item for item in references if item.category == category])
            for category in Reference.Category
        ]
        return render(request, "poe2/home.html", {"groups": groups})

    @staticmethod
    def farming(request, slug=None):
        return HomeController._guide(request, "farming", guides.FARMING, slug)

    @staticmethod
    def craft(request, slug=None):
        return HomeController._guide(request, "craft", guides.CRAFT, slug)

    @staticmethod
    def _guide(request, section, catalog, slug):
        context = {
            "section": section,
            "index_route": f"poe2:{section}",
            "detail_route": f"poe2:{section}_detail",
            "heading": "Idées de farm" if section == "farming" else "Guides de craft",
        }
        if slug is None:
            return render(request, "poe2/guides.html", {**context, "catalog": catalog})
        if slug not in catalog:
            raise Http404
        context.update(guide=catalog[slug], prices=GuidePrices())
        return render(request, f"poe2/{section}/{slug}.html", context)

    @staticmethod
    def todo(request):
        form = PlanForm(request.POST if request.method == "POST" else None)
        if form.is_valid():
            form.instance.owner = request.user
            form.save()
            return redirect("poe2:todo")
        plans = Plan.objects.filter(owner=request.user).order_by("completed", "-id")
        return render(request, "poe2/todo.html", {"plans": plans, "form": form})

    @staticmethod
    @require_POST
    def toggle(request, plan_id):
        plan = get_object_or_404(Plan, pk=plan_id, owner=request.user)
        plan.completed = not plan.completed
        plan.save(update_fields=["completed"])
        return redirect("poe2:todo")
