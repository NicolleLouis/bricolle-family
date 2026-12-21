import pytest

from poe2.models import Plan, Reference


pytestmark = pytest.mark.django_db


def test_empty_pages(admin_client):
    assert "/poe2/" in admin_client.get("/games").content.decode()
    for path in ("", "farming/", "craft/", "todo/"):
        assert admin_client.get(f"/poe2/{path}").status_code == 200


def test_links(admin_client):
    Reference.objects.create(title="Market", category="trade", url="https://example.org")
    page = admin_client.get("/poe2/").content.decode()
    assert "https://example.org" in page
    assert "https://guides-factory.com/games/path-of-exile-2/craft" in page
    assert "https://maxroll.gg/poe2/currency" in page


@pytest.mark.parametrize("section", ["craft", "farming"])
def test_unlisted_templates_are_private(admin_client, section):
    assert admin_client.get(f"/poe2/{section}/example/").status_code == 404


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


def test_edit_personal_plan(admin_client, admin_user, django_user_model):
    plan = Plan.objects.create(owner=admin_user, title="Maps", completed=True)
    edit = f"/poe2/todo/{plan.pk}/edit/"
    assert edit in admin_client.get("/poe2/todo/").content.decode()
    assert b'value="Maps"' in admin_client.get(edit).content
    assert admin_client.post(edit, {"title": " "}).context["form"].errors
    assert admin_client.post(edit, {"title": "Atlas"}).url == "/poe2/todo/"
    admin_client.force_login(django_user_model.objects.create(username="other", is_staff=True))
    assert admin_client.get(edit).status_code == 404
    assert admin_client.post(edit, {"title": "Other"}).status_code == 404
    plan.refresh_from_db()
    assert plan.title == "Atlas" and plan.completed
    assert Plan.objects.count() == 1


def test_delete_selected_completed_plans(admin_client, admin_user, django_user_model):
    other = django_user_model.objects.create(username="other")
    selected = Plan.objects.create(owner=admin_user, title="Maps", completed=True)
    kept = Plan.objects.create(owner=admin_user, title="Atlas", completed=True)
    active = Plan.objects.create(owner=admin_user, title="Craft")
    private = Plan.objects.create(owner=other, title="Other", completed=True)
    delete = "/poe2/todo/delete-completed/"
    assert delete in admin_client.get("/poe2/todo/").content.decode()
    assert admin_client.get(delete).status_code == 405
    admin_client.post(delete)
    assert Plan.objects.count() == 4
    response = admin_client.post(delete, {"plans": [selected.pk, active.pk, private.pk]})
    assert response.url == "/poe2/todo/"
    assert set(Plan.objects.all()) == {kept, active, private}
    admin_client.post(delete, {"plans": [kept.pk]})
    assert delete not in admin_client.get("/poe2/todo/").content.decode()
