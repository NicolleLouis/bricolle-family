import pytest
from django.contrib.auth.models import Permission
from django.urls import reverse

from baby_name.factories.user import UserFactory
from righteous_mind.models import SurveyResponse


@pytest.mark.django_db
def test_admin_can_review_completed_and_partial_responses(client):
    reviewer = UserFactory(is_staff=True)
    reviewer.user_permissions.add(Permission.objects.get(
        content_type__app_label="righteous_mind",
        codename="view_surveyresponse",
    ))
    completed = SurveyResponse.objects.create(
        user=UserFactory(username="camille", first_name="Camille"),
        answers=[1, 0, 0, 0, 0, 2, 0, 0, 0, 0],
    )
    partial = SurveyResponse.objects.create(user=UserFactory(username="louise"), answers=[0])

    client.force_login(reviewer)
    list_url = reverse("admin:righteous_mind_surveyresponse_changelist")
    listing = client.get(list_url).content.decode()
    assert "camille" in listing
    assert "10 sur 10" in listing
    assert "1 sur 10" in listing
    assert "En cours" in listing
    assert "-3" in listing
    search = client.get(list_url, {"q": "Camille"}).content.decode()
    assert "camille" in search
    assert "louise" not in search

    detail_url = reverse("admin:righteous_mind_surveyresponse_change", args=[completed.pk])
    detail = client.get(detail_url)
    assert detail.status_code == 200
    html = detail.content.decode()
    assert "Contribution au score" in html
    assert "<strong>100 €</strong>" in html
    assert "<strong>10\u202f000 €</strong>" in html
    assert "<td>-3</td>" in html
    assert client.post(detail_url, {"answers": "[]"}).status_code == 403
    completed.refresh_from_db()
    assert completed.answers == [1, 0, 0, 0, 0, 2, 0, 0, 0, 0]

    partial_detail = client.get(
        reverse("admin:righteous_mind_surveyresponse_change", args=[partial.pk])
    ).content.decode()
    assert "<strong>0 €</strong>" in partial_detail
    assert "Sans réponse" in partial_detail

    client.force_login(completed.user)
    assert client.get(detail_url).url == reverse("home")
