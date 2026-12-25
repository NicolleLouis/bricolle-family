from django.forms import modelform_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from django.http import Http404

from poe2 import guides
from poe2.models import Plan, Reference
from poe2.services.amulet_finish import AmuletFinish
from poe2.services.chronal_sceptre import ChronalSceptre
from poe2.services.essence_reroll import EssenceReroll
from poe2.services.hysteria import HysteriaBoots
from poe2.services.magic_rings import MagicRings
from poe2.services.massive_mitts import MassiveMitts
from poe2.services.plans import PersonalPlans
from poe2.services.prices import GuidePrices
from poe2.services.sceptre_outcomes import SceptreOutcomes
from poe2.services.sceptre_rare import RareSceptre
from poe2.services.sirenscale import SirenscaleGloves
from poe2.services.skill_amulets import SkillAmulets
from poe2.services.trialmaster import TrialmasterBudget


MAGIC_CRAFTS = {
    "massive-mitts": MassiveMitts,
    "sirenscale-gloves": SirenscaleGloves,
    "skill-amulets": SkillAmulets,
}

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
            "heading": "Farming guides" if section == "farming" else "Crafting guides",
        }
        if slug is None:
            return render(request, "poe2/guides.html", {**context, "catalog": catalog})
        if slug not in catalog:
            raise Http404
        context.update(guide=catalog[slug], prices=GuidePrices())
        if section == "farming" and slug == "the-trialmaster":
            save = request.method == "POST"
            budget = TrialmasterBudget(context["prices"]).calculate(
                request.POST if save else request.GET, owner=request.user, save=save,
            )
            if budget.get("saved"):
                query = f"?fate={budget['selected']}" if budget["selected"] else ""
                return redirect(request.path + query)
            context["budget"] = budget
        calculator = MAGIC_CRAFTS.get(slug) if section == "craft" else None
        stage = request.GET.get("stage")
        if section == "craft" and slug == "chronal-sceptre":
            if stage == "magic":
                calculator = ChronalSceptre
            elif stage in ("perfect", "greater"):
                context.update(RareSceptre.calculate(context["prices"], stage))
                if stage == "greater":
                    result = SceptreOutcomes.calculate(
                        context["prices"], request.user, context["routes"],
                        request.POST if request.method == "POST" else None,
                    )
                    if result["saved"]:
                        anchor = "sale-prices" if result.get("cleared") else "outcomes"
                        return redirect(request.path + "?stage=greater#" + anchor)
                    context.update(result)
        if calculator is SkillAmulets and stage == "finish":
            calculator = AmuletFinish
        if calculator:
            result = calculator.calculate(context["prices"], request.user, request.POST if request.method == "POST" else None)
            if result["saved"]:
                return redirect(request.get_full_path())
            context.update(result)
        if section == "craft" and slug == "magic-rings":
            context.update(MagicRings.calculate(context["prices"]))
        if section == "craft" and slug == "hysteria-boots":
            context.update(HysteriaBoots.calculate(context["prices"], request.GET))
        if section == "craft" and slug == "essence-reroll":
            context.update(EssenceReroll.calculate(context["prices"]))
        return render(request, f"poe2/{section}/{slug}.html", context)

    @staticmethod
    def todo(request, plan_id=None):
        plans = Plan.objects.filter(owner=request.user).order_by("completed", "-id")
        plan = get_object_or_404(plans, pk=plan_id) if plan_id is not None else None
        form = PlanForm(request.POST if request.method == "POST" else None, instance=plan)
        if form.is_valid():
            if plan is None:
                form.instance.owner = request.user
                form.save()
            else:
                plan.save(update_fields=["title"])
            return redirect("poe2:todo")
        return render(request, "poe2/todo.html", {
            "plans": plans,
            "form": form,
            "editing": plan is not None,
            "completed": plans.filter(completed=True),
        })

    @staticmethod
    @require_POST
    def delete_completed(request):
        selected_ids = [int(value) for value in request.POST.getlist("plans")
                        if value.isascii() and value.isdigit() and len(value) <= 18]
        PersonalPlans.delete_completed(request.user, selected_ids)
        return redirect("poe2:todo")

    @staticmethod
    @require_POST
    def toggle(request, plan_id):
        plan = get_object_or_404(Plan, pk=plan_id, owner=request.user)
        plan.completed = not plan.completed
        plan.save(update_fields=["completed"])
        return redirect("poe2:todo")
