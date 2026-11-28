import pytest
from django.urls import reverse

from baby_name.factories.user import UserFactory
from righteous_mind.models import GlobalResultRating, SurveyResponse
from righteous_mind.services.moral_score import MoralScore
from righteous_mind.services.result_board import ResultBoard
from righteous_mind.services.survey import Survey


@pytest.mark.parametrize(
    ("answers", "contributions", "total"),
    [
        ([1, 0, 1, 2, 4, 2, 0, 2, 1, 0], (-3, 0, 3, 0, -4), -4),
        ([4, 4, 0, 0, 0, 0, 0, 4, 4, 4], (4, 4, 8, 8, 8), 32),
        ([0, 0, 4, 4, 4, 4, 4, 0, 0, 0], (-8, -8, -4, -4, -4), -28),
        ([0] * 10, (0, 0, 0, 0, 0), 0),
    ],
)
def test_moral_score_applies_signed_contributions(answers, contributions, total):
    score = MoralScore.from_answers(answers)
    assert score.contributions == contributions
    assert score.total == total


@pytest.mark.django_db
def test_participants_are_sorted_and_include_only_completed_surveys():
    left = SurveyResponse.objects.create(
        user=UserFactory(first_name="Ariane", last_name="Dupont"),
        answers=[1, 0, 0, 0, 0, 2, 0, 0, 0, 0],
    )
    centre = SurveyResponse.objects.create(user=UserFactory(username="camille"), answers=[0] * 10)
    right = SurveyResponse.objects.create(user=UserFactory(), answers=[4, 4, 0, 0, 0, 0, 0, 4, 4, 4])
    draft = SurveyResponse.objects.create(user=UserFactory(), answers=[0] * 9)

    assert ResultBoard(Survey(draft.user)).participants() == []
    participants = ResultBoard(Survey(centre.user)).participants()
    assert [participant.response_id for participant in participants] == [left.pk, centre.pk, right.pk]
    assert [participant.score for participant in participants] == [-3, 0, 32]
    assert [participant.position for participant in participants] == pytest.approx([0, 100 * 3 / 35, 100])
    assert participants[0].name == "Ariane Dupont"
    assert participants[1].name == "camille"
    assert participants[1].is_current_user


@pytest.mark.django_db
@pytest.mark.parametrize("participant_count", [1, 2])
def test_participants_with_a_single_distinct_score_are_centered(participant_count):
    responses = [
        SurveyResponse.objects.create(user=UserFactory(), answers=[4, 4, 0, 0, 0, 0, 0, 4, 4, 4])
        for _ in range(participant_count)
    ]

    participants = ResultBoard(Survey(responses[0].user)).participants()

    assert [participant.position for participant in participants] == [50.0] * participant_count


@pytest.mark.django_db
def test_global_rating_can_be_updated_without_duplicating_votes():
    first = SurveyResponse.objects.create(user=UserFactory(), answers=[0] * 10)
    second = SurveyResponse.objects.create(user=UserFactory(), answers=[0] * 10)
    draft = SurveyResponse.objects.create(user=UserFactory(), answers=[0] * 9)

    board = ResultBoard(Survey(first.user))
    assert [(option.vote_count, option.selected) for option in board.rating_options()] == [(0, False), (0, False)]
    assert board.rate("true")
    assert [option.vote_count for option in board.rating_options()] == [1, 0]
    assert board.rate("false")
    assert [option.vote_count for option in board.rating_options()] == [0, 1]
    assert ResultBoard(Survey(second.user)).rate("true")
    assert not ResultBoard(Survey(draft.user)).rate("false")
    assert GlobalResultRating.objects.count() == 2

    assert [(option.label, option.vote_count, option.selected) for option in board.rating_options()] == [
        ("Oui", 1, False), ("Non", 1, True),
    ]


@pytest.mark.django_db
def test_father_slap_rates_group_completed_participants_by_their_answer(client):
    for name, answer in (("Zoé", 0), ("Ariane", 0), ("Basile", 2), ("Camille", 4)):
        responses = [1] * 10
        responses[8] = answer
        SurveyResponse.objects.create(user=UserFactory(first_name=name), answers=responses)

    draft = SurveyResponse.objects.create(user=UserFactory(first_name="Sacha"), answers=[0] * 9)
    assert ResultBoard(Survey(draft.user)).father_slap_rates() == ()

    client.force_login(SurveyResponse.objects.get(user__first_name="Ariane").user)
    page = client.get(reverse("righteous_mind:result"))
    assert page.context["father_slap_rates"] == (
        ("0 €", ["Ariane", "Zoé"]),
        ("100 €", []),
        ("10\u202f000 €", ["Basile"]),
        ("1\u202f000\u202f000 €", []),
        ("Je ne le ferais jamais, quel que soit le montant d’argent", ["Camille"]),
    )
    content = page.content.decode()
    assert content.index('id="appreciation"') < content.index("Argent que papa pourrait nous faire gagner")
    assert "<dt>0 € par gifle</dt>" in content
    assert '<dd class="mb-0">Ariane, Zoé</dd>' in content


@pytest.mark.django_db
def test_results_render_one_axis_and_restrict_global_rating_posts(client):
    voter = SurveyResponse.objects.create(user=UserFactory(), answers=[0] * 10)
    SurveyResponse.objects.create(
        user=UserFactory(first_name="Ariane", last_name="Dupont"),
        answers=[1, 0, 0, 0, 0, 2, 0, 0, 0, 0],
    )
    draft = SurveyResponse.objects.create(
        user=UserFactory(first_name="Sacha", last_name="Martin"),
        answers=[0] * 9,
    )
    results_url = reverse("righteous_mind:result")
    client.force_login(draft.user)
    assert client.post(results_url, {"choice": "true"}).url == reverse("righteous_mind:survey")
    assert not GlobalResultRating.objects.exists()

    client.force_login(voter.user)
    assert client.post(results_url, {"choice": "partly"}).status_code == 400
    assert client.post(results_url, {"choice": "true"}).url == f"{results_url}#appreciation"

    page = client.get(results_url)
    content = page.content.decode()
    assert "Ariane Dupont" in content
    assert "Sacha Martin" not in content
    assert content.count("<form ") == 1
    assert content.count("data-moral-axis") == 1
    assert content.count("data-axis-participant") == 2
    assert "<strong>-3</strong>" not in content
    assert ">0</span>" not in content
    assert "--axis-position: 0.0%" in content
    assert "--axis-position: 100.0%" in content
    assert 'aria-pressed="true"' in content
    assert "sans valeur d’évaluation individuelle" in content
    assert "Oui <span class=\"ms-1\">(1)</span>" in content
    assert "Non <span class=\"ms-1\">(0)</span>" in content
    assert page["Cache-Control"].endswith("private")
