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
    assert board.minimum == 0
    assert board.maximum == Decimal("9999")
    assert board.participants[0].is_current_user
    assert [participant.name for participant in board.refusals] == [refused.participant.username]
    assert board.refusals[0].position is None


def test_axis_starts_at_the_lowest_amount_when_it_is_positive():
    question = QuestionFactory()
    lowest = AnswerFactory(question=question, amount=99)
    AnswerFactory(question=question, amount=999)
    AnswerFactory(question=question, amount=9999)

    board = ResultBoard.for_question(question, lowest.participant)

    assert board.minimum == 99
    assert board.maximum == 9999
    assert [participant.position for participant in board.participants] == pytest.approx([0, 50, 100])


@pytest.mark.parametrize("amount", [0, 350])
def test_tied_answers_share_a_single_endpoint(amount):
    answer = AnswerFactory(amount=amount)
    AnswerFactory(question=answer.question, amount=amount)

    board = ResultBoard.for_question(answer.question, answer.participant)

    assert [participant.position for participant in board.participants] == [0, 0]
    assert board.minimum == board.maximum == amount
