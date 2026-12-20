import pytest

from poe2.models import CraftGuide, CraftStep, FarmingGuide, Plan, Reference


pytestmark = pytest.mark.django_db


def test_empty_pages(admin_client):
    assert "/poe2/" in admin_client.get("/games").content.decode()
    for path in ("", "farming/", "craft/", "todo/"):
        assert admin_client.get(f"/poe2/{path}").status_code == 200


def test_guides_and_links(admin_client):
    Reference.objects.create(title="Market", category="trade", url="https://example.org")
    assert "https://example.org" in admin_client.get("/poe2/").content.decode()
    farm = FarmingGuide.objects.create(title="Maps", description="Farm strategy")
    assert b"Farm strategy" in admin_client.get(f"/poe2/farming/{farm.pk}/").content
    guide = CraftGuide.objects.create(title="Bow", base="Wood", target="Rare")
    for position in [2, 1]:
        CraftStep.objects.create(guide=guide, position=position, instruction="Roll", cost=f"Cost {position}")
    page = admin_client.get("/poe2/craft/").content
    assert page.index(b"Cost 1") < page.index(b"Cost 2")


def test_personal_plans(admin_client, django_user_model):
    admin_client.post("/poe2/todo/", {"title": "Maps"})
    plan = Plan.objects.get()
    toggle = f"/poe2/todo/{plan.pk}/toggle/"
    assert admin_client.get(toggle).status_code == 405
    for completed in (True, False):
        admin_client.post(toggle)
        plan.refresh_from_db()
        assert plan.completed == completed
    admin_client.force_login(django_user_model.objects.create(username="other", is_staff=True))
    assert b"Maps" not in admin_client.get("/poe2/todo/").content
    assert admin_client.post(toggle).status_code == 404
