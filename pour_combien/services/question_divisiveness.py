from math import log10
from statistics import pstdev

from django.db.models import Prefetch

from pour_combien.models import Answer


class QuestionDivisiveness:
    @classmethod
    def with_scores(cls, questions):
        questions = list(
            questions.prefetch_related(
                Prefetch("answers", queryset=Answer.objects.only("question_id", "amount"))
            )
        )
        for question in questions:
            amounts = [answer.amount for answer in question.answers.all()]
            question.answer_count = len(amounts)
            question.divisiveness_score = cls._score(amounts)
        return questions

    @staticmethod
    def _score(amounts):
        if len(amounts) < 2:
            return None

        maximum_amount = max((amount for amount in amounts if amount is not None), default=0)
        refusal_amount = max(10_000_000, 10 * maximum_amount)
        return pstdev(
            log10(1 + (refusal_amount if amount is None else amount)) for amount in amounts
        )
