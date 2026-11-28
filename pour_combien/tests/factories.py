import factory
from django.contrib.auth import get_user_model

from pour_combien.models import Answer, Question


class ParticipantFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = get_user_model()

    username = factory.Sequence(lambda number: f"participant-{number}")


class QuestionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Question

    text = factory.Sequence(lambda number: f"Question {number}")


class AnswerFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Answer

    question = factory.SubFactory(QuestionFactory)
    participant = factory.SubFactory(ParticipantFactory)
    amount = 100
