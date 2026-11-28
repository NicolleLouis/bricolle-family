import pytest
from django.urls import reverse

from baby_name.factories.user import UserFactory
from righteous_mind.models import GlobalResultRating, SurveyResponse
from righteous_mind.questions import ANSWER_CHOICES, QUESTIONS

pytestmark = pytest.mark.django_db


def test_more_links_to_the_app_and_book_is_available_before_the_survey(client):
    client.force_login(UserFactory())
    home_url = reverse("righteous_mind:home")
    result_url = reverse("righteous_mind:result")
    book_url = reverse("righteous_mind:book")

    assert f'href="{home_url}"' in client.get(reverse("more")).content.decode()
    home = client.get(home_url)
    assert home.status_code == 200
    assert f'href="{book_url}"' in home.content.decode()
    assert f'href="{result_url}"' not in home.content.decode()

    book = client.get(book_url).content.decode()
    assert "Louis en a un exemplaire et sera ravi de vous le prêter." in book
    assert "https://www.amazon.com/dp/0307455777" in book
    assert f'href="{result_url}"' not in book


def test_user_answers_one_scenario_at_a_time_and_only_sees_their_own_result(client):
    user = UserFactory()
    client.force_login(user)
    home_url = reverse("righteous_mind:home")
    survey_url = reverse("righteous_mind:survey")
    result_url = reverse("righteous_mind:result")
    assert client.get(result_url).url == survey_url

    invalid = client.post(survey_url, {"question_number": "1", "answer": "99"})
    assert invalid.status_code == 200
    assert invalid.context["form"].errors

    for question_number, question in enumerate(QUESTIONS, start=1):
        page = client.get(survey_url)
        html = page.content.decode()
        assert f"Question {question_number} sur 10" in html
        assert question.description in html
        assert all(answer_label in html for _, answer_label in ANSWER_CHOICES)
        assert not any(other.description in html for other in QUESTIONS if other != question)

        response = client.post(survey_url, {"question_number": question_number, "answer": question_number % 5})
        assert response.url == (result_url if question_number == 10 else survey_url)

        if question_number == 1:
            client.logout()
            client.force_login(user)

    result = client.get(result_url)
    assert result.status_code == 200
    assert "Tendance morale des participants" in result.content.decode()
    assert f'href="{result_url}"' in client.get(home_url).content.decode()

    client.force_login(UserFactory())
    assert client.get(result_url).url == survey_url
    assert "Question 1 sur 10" in client.get(survey_url).content.decode()


def test_anonymous_user_is_redirected_to_login(client):
    result_url = reverse("righteous_mind:result")
    assert client.get(result_url).url == f'{reverse("login")}?next={result_url}'


def test_completed_survey_can_be_kept_or_restarted(client):
    response = SurveyResponse.objects.create(user=UserFactory(username="participant_a"), answers=[0] * 10)
    other = SurveyResponse.objects.create(user=UserFactory(), answers=[1] * 10)
    GlobalResultRating.objects.create(voter=response, choice="true")
    client.force_login(response.user)
    survey_url = reverse("righteous_mind:survey")
    result_url = reverse("righteous_mind:result")
    restart_url = reverse("righteous_mind:restart_survey")

    confirmation = client.get(survey_url)
    assert confirmation.status_code == 200
    html = confirmation.content.decode()
    assert "Vous avez déjà répondu au sondage" in html
    assert f'href="{result_url}">Non, voir le résultat' in html
    assert f'action="{restart_url}"' in html
    assert client.get(result_url).status_code == 200
    assert client.get(restart_url).status_code == 405
    response.refresh_from_db()
    assert response.answers == [0] * 10

    restart = client.post(restart_url, follow=True)
    assert restart.redirect_chain == [(survey_url, 302)]
    assert "Question 1 sur 10" in restart.content.decode()
    assert client.get(result_url).url == survey_url

    client.force_login(other.user)
    assert response.user.username not in client.get(result_url).content.decode()
    other.refresh_from_db()
    assert other.answers == [1] * 10
    assert GlobalResultRating.objects.filter(voter=response, choice="true").exists()

    client.force_login(response.user)
    for question_number in range(1, len(QUESTIONS) + 1):
        latest_submission = client.post(survey_url, {"question_number": question_number, "answer": 2})
    assert latest_submission.url == result_url
    assert response.user.username in client.get(result_url).content.decode()
    response.refresh_from_db()
    assert response.answers == [2] * 10
