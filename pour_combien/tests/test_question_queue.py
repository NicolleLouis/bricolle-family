from decimal import Decimal

import pytest

from pour_combien.services.question_queue import QuestionQueue
from pour_combien.tests.factories import AnswerFactory, ParticipantFactory, QuestionFactory

pytestmark = pytest.mark.django_db


def test_next_question_skips_the_users_answers_and_keeps_creation_order():
    first, second, third = QuestionFactory.create_batch(3)
    participant = ParticipantFactory()
    AnswerFactory(question=first, participant=participant, amount=None)
    AnswerFactory(question=second)
    queue = QuestionQueue(participant)

    assert queue.next_question() == second
    queue.submit(second, Decimal("0"))
    assert queue.next_question() == third
    queue.submit(third, None)
    assert queue.next_question() is None


def test_submit_keeps_the_first_answer_when_retried():
    question = QuestionFactory()
    participant = ParticipantFactory()
    queue = QuestionQueue(participant)

    queue.submit(question, Decimal("123.45"))
    queue.submit(question, None)

    answer = question.answers.get()
    assert answer.participant == participant
    assert answer.amount == Decimal("123.45")
