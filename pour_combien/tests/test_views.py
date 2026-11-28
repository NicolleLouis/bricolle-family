from decimal import Decimal

import pytest
from django.urls import reverse

from pour_combien.models import Question
from pour_combien.tests.factories import AnswerFactory, ParticipantFactory, QuestionFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def participant(client):
    user = ParticipantFactory()
    client.force_login(user)
    return user


def test_anonymous_user_is_redirected_to_login(client):
    home = reverse("pour_combien:home")

    assert client.get(home).url == f"{reverse('login')}?next={home}"


def test_history_search_filters_results_and_shows_an_empty_state(client, participant):
    matching_question = QuestionFactory(text="descendre les Alpes à skis")
    other_question = QuestionFactory(text="dormir dans le jardin")
    history_page = reverse("pour_combien:history")

    response = client.get(history_page, {"q": "skis Alpes"})
    assert list(response.context["questions"]) == [matching_question]
    assert 'value="skis Alpes"' in response.content.decode()
    assert reverse("pour_combien:results", args=(other_question.pk,)) not in response.content.decode()

    response = client.get(history_page, {"q": "volcan"})
    assert "Aucune question ne correspond à votre recherche." in response.content.decode()


@pytest.mark.parametrize("question_text", [
    "dormiriez-vous à la belle étoile",
    "Pour combien dormiriez-vous à la belle étoile ?",
])
def test_family_member_can_create_answer_and_open_results(client, participant, question_text):
    answer_page = reverse("pour_combien:home")
    create_page = reverse("pour_combien:create")
    history_page = reverse("pour_combien:history")

    assert answer_page in client.get(reverse("home")).content.decode()
    empty_page = client.get(answer_page).content.decode()
    assert "Plus d’énigme disponible" in empty_page
    assert create_page in empty_page and history_page in empty_page

    create_form = client.get(create_page).content.decode()
    assert 'id="question-prefix">Pour combien:</span>' in create_form
    assert 'id="question-suffix">?</span>' in create_form

    assert client.post(create_page, {"text": question_text}).url == answer_page
    question = Question.objects.get()
    assert question.text == question_text
    display_text = "Pour combien: dormiriez-vous à la belle étoile ?"
    assert display_text in client.get(answer_page).content.decode()

    results_page = reverse("pour_combien:results", args=(question.pk,))
    response = client.post(
        reverse("pour_combien:answer", args=(question.pk,)), {"amount": "1 234,50"}, follow=True
    )
    assert response.redirect_chain == [(results_page, 302)]
    assert response.status_code == 200
    assert "data-participant-axis" in response.content.decode()
    assert question.answers.get(participant=participant).amount == Decimal("1234.50")
    assert "Plus d’énigme disponible" in client.get(answer_page).content.decode()

    AnswerFactory(question=question, amount=None, participant__first_name="Camille")
    history = client.get(history_page).content.decode()
    assert results_page in history
    assert display_text in history
    assert 'style="--score-hue: 215;"' in history
    assert "Clivage 1,95" in history
    results = client.get(results_page).content.decode()
    next_question_link = f'class="btn btn-primary" href="{answer_page}">Nouvelle question</a>'
    history_link = f'class="btn btn-outline-secondary" href="{history_page}">Historique</a>'
    assert results.index(next_question_link) < results.index(history_link)
    assert "Échelle logarithmique" not in results
    assert "Réponses des participants" not in results
    assert display_text in results
    assert "1\xa0234,50" in results or "1\u202f234,50" in results
    assert "Pour rien au monde" in results
    assert "Camille" in results


@pytest.mark.parametrize("choice, amount", [
    ("0", Decimal("0")),
    ("100", Decimal("100")),
    ("1000", Decimal("1000")),
    ("10000", Decimal("10000")),
    ("100000", Decimal("100000")),
    ("1000000", Decimal("1000000")),
    ("never", None),
])
def test_quick_choices_submit_even_with_a_partial_custom_amount(client, participant, choice, amount):
    question = QuestionFactory()
    response = client.post(
        reverse("pour_combien:answer", args=(question.pk,)), {"choice": choice, "amount": "?"}
    )

    assert response.url == reverse("pour_combien:results", args=(question.pk,))
    assert question.answers.get(participant=participant).amount == amount


@pytest.mark.parametrize("amount", ["", "-1", "0,001", "NaN"])
def test_invalid_custom_amount_leaves_the_question_unanswered(client, participant, amount):
    question = QuestionFactory()
    response = client.post(reverse("pour_combien:answer", args=(question.pk,)), {"amount": amount})

    assert response.status_code == 200
    assert response.context["form"].errors["amount"]
    assert not question.answers.exists()
