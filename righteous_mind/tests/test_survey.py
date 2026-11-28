import pytest

from baby_name.factories.user import UserFactory
from righteous_mind.models import SurveyResponse
from righteous_mind.services.survey import Survey

pytestmark = pytest.mark.django_db


def test_submit_saves_only_the_next_valid_answer():
    user = UserFactory()
    survey = Survey(user)
    survey.submit(2, 1)
    assert not SurveyResponse.objects.filter(user=user).exists()

    with pytest.raises(ValueError):
        survey.submit(1, 5)

    other_tab = Survey(user)
    survey.submit(1, 0)
    other_tab.submit(1, 4)
    Survey(user).submit(1, 4)
    assert Survey(user).answers == [0]

    survey.submit(2, 3)
    assert Survey(user).answers == [0, 3]


def test_result_compares_the_two_columns_after_the_last_answer():
    answers = [0, 1, 2, 3, 4, 4, 3, 2, 1, 0]
    response = SurveyResponse.objects.create(user=UserFactory(), answers=answers[:-1])
    survey = Survey(response.user)
    assert survey.result() is None

    survey.submit(10, answers[-1])
    result = survey.result()
    assert [pair.difference for pair in result.pairs] == [4, 2, 0, -2, -4]
    assert result.first_total == result.second_total == 10
    assert result.pairs[0].first_answer == "0 €"
    assert result.pairs[0].second_answer.startswith("Je ne le ferais jamais")

    survey.submit(11, 4)
    response.refresh_from_db()
    assert response.answers == answers


def test_restart_clears_the_completed_attempt_without_clearing_new_progress():
    response = SurveyResponse.objects.create(user=UserFactory(), answers=[0] * 10)
    survey = Survey(response.user)
    stale_survey = Survey(response.user)

    survey.restart()
    assert survey.answers == []
    assert survey.result() is None

    survey.submit(1, 1)
    stale_survey.restart()
    survey.restart()
    response.refresh_from_db()
    assert response.answers == [1]
