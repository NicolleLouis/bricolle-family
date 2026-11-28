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
