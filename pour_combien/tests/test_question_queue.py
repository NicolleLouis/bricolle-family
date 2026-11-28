from decimal import Decimal

import pytest

from pour_combien.models import Question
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


def test_next_question_prioritizes_divisiveness_scores_among_unanswered_questions():
    unscored, unanimous, moderate, divisive, answered = QuestionFactory.create_batch(5)
    participant = ParticipantFactory()
    for question, amounts in (
        (unanimous, [100, 100]),
        (moderate, [100, 1_000]),
        (divisive, [100, None]),
    ):
        for amount in amounts:
            AnswerFactory(question=question, amount=amount)
    AnswerFactory(question=answered, participant=participant, amount=None)
    AnswerFactory(question=answered, amount=0)
    queue = QuestionQueue(participant)

    for expected in (divisive, moderate, unanimous, unscored):
        assert queue.next_question() == expected
        queue.submit(expected, Decimal("0"))

    assert queue.next_question() is None


def test_next_question_breaks_equal_scores_by_creation_date_then_identifier():
    smallest_identifier, oldest, newest = QuestionFactory.create_batch(3)
    Question.objects.filter(pk=smallest_identifier.pk).update(created_at=newest.created_at)
    for question in (smallest_identifier, oldest, newest):
        AnswerFactory(question=question, amount=100)
        AnswerFactory(question=question, amount=None)
    queue = QuestionQueue(ParticipantFactory())

    assert queue.next_question() == oldest
    queue.submit(oldest, None)
    assert queue.next_question() == smallest_identifier


def test_submit_keeps_the_first_answer_when_retried():
    question = QuestionFactory()
    participant = ParticipantFactory()
    queue = QuestionQueue(participant)

    queue.submit(question, Decimal("123.45"))
    queue.submit(question, None)

    answer = question.answers.get()
    assert answer.participant == participant
    assert answer.amount == Decimal("123.45")
