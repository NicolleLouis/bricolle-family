from math import log10

import pytest

from pour_combien.services.question_history import QuestionHistory
from pour_combien.tests.factories import AnswerFactory, QuestionFactory

pytestmark = pytest.mark.django_db


def test_search_requires_all_terms_in_any_order_and_ignores_case_and_accents():
    first_match = QuestionFactory(text="traverser la France à vélo en été")
    only_one_term = QuestionFactory(text="faire le tour du monde à vélo")
    second_match = QuestionFactory(text="partir tout l’été sans vélo")
    AnswerFactory(question=first_match)

    history = QuestionHistory()
    matches = list(history.questions("  ETE   velo  "))
    assert matches == [second_match, first_match]
    assert matches[1].answer_count == 1
    assert list(history.questions("L'ETE")) == [second_match]
    assert list(history.questions("  ")) == [second_match, only_one_term, first_match]


def test_questions_are_sorted_by_logarithmic_dispersion_with_unscored_questions_last():
    most_divisive = QuestionFactory()
    moderately_divisive = QuestionFactory(text="partir à vélo")
    unanimous = QuestionFactory()
    single_answer = QuestionFactory()
    unanswered = QuestionFactory()
    for question, amounts in (
        (most_divisive, [0, None]),
        (moderately_divisive, [100, 10_000]),
        (unanimous, [None, None]),
        (single_answer, [100]),
    ):
        for amount in amounts:
            AnswerFactory(question=question, amount=amount)

    history = QuestionHistory()
    ranked = history.questions("")

    assert ranked == [most_divisive, moderately_divisive, unanimous, unanswered, single_answer]
    assert ranked[0].divisiveness_score == pytest.approx(log10(10_000_001) / 2)
    assert ranked[1].divisiveness_score == pytest.approx((log10(10_001) - log10(101)) / 2)
    assert ranked[2].divisiveness_score == 0
    assert [question.divisiveness_score for question in ranked[3:]] == [None, None]
    assert ranked[0].divisiveness_hue == 360
    assert 215 < ranked[1].divisiveness_hue < 360
    assert ranked[2].divisiveness_hue == 215
    assert history.questions("vélo")[0].divisiveness_hue == ranked[1].divisiveness_hue


def test_refusal_counts_as_ten_times_the_largest_amount_when_above_the_minimum():
    question = QuestionFactory()
    AnswerFactory(question=question, amount=2_000_000)
    AnswerFactory(question=question, amount=None)

    [result] = QuestionHistory().questions("")

    assert result.divisiveness_score == pytest.approx((log10(20_000_001) - log10(2_000_001)) / 2)
