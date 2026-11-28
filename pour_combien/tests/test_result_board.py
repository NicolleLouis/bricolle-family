from decimal import Decimal

import pytest

from pour_combien.services.result_board import ResultBoard
from pour_combien.tests.factories import AnswerFactory, QuestionFactory

pytestmark = pytest.mark.django_db


def test_amounts_use_a_logarithmic_axis_and_refusals_have_no_numeric_position():
    question = QuestionFactory()
    free = AnswerFactory(question=question, amount=0)
    AnswerFactory(question=question, amount=99)
    AnswerFactory(question=question, amount=9999)
    refused = AnswerFactory(question=question, amount=None)
    AnswerFactory(amount=123456)

    board = ResultBoard.for_question(question, free.participant)

    assert [participant.position for participant in board.participants] == pytest.approx([0, 50, 100])
    assert board.maximum == Decimal("9999")
    assert board.participants[0].is_current_user
    assert [participant.name for participant in board.refusals] == [refused.participant.username]
    assert board.refusals[0].position is None


def test_zero_only_answers_stay_at_the_zero_endpoint():
    answer = AnswerFactory(amount=0)

    board = ResultBoard.for_question(answer.question, answer.participant)

    assert board.participants[0].position == 0
    assert board.maximum > 0
