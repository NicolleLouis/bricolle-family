from django.forms import modelform_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from poe2.models import CraftGuide, FarmingGuide, Plan, Reference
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
    def farming(request):
        return render(request, "poe2/farming.html", {"guides": FarmingGuide.objects.all()})

    @staticmethod
    def farm(request, guide_id):
        guide = get_object_or_404(FarmingGuide, pk=guide_id)
        guide.description = GuidePrices().render(guide.description)
        return render(request, "poe2/farm.html", {"guide": guide})

    @staticmethod
    def craft(request):
        guides = CraftGuide.objects.prefetch_related("steps")
        prices = GuidePrices()
        for guide in guides:
            guide.base = prices.render(guide.base)
            guide.target = prices.render(guide.target)
            for step in guide.steps.all():
                step.instruction = prices.render(step.instruction)
                step.cost = prices.render(step.cost)
        return render(request, "poe2/craft.html", {"guides": guides})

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
