from math import log10
from statistics import pstdev
from unicodedata import category, normalize

from django.db.models import Prefetch

from pour_combien.models import Answer, Question


class QuestionHistory:
    def questions(self, search):
        questions = list(
            Question.objects.prefetch_related(
                Prefetch("answers", queryset=Answer.objects.only("question_id", "amount"))
            )
        )
        for question in questions:
            amounts = [answer.amount for answer in question.answers.all()]
            question.answer_count = len(amounts)
            question.divisiveness_score = self._divisiveness_score(amounts)

        questions.sort(
            key=lambda question: (
                question.divisiveness_score is not None,
                question.divisiveness_score,
            ),
            reverse=True,
        )
        scored_questions = [
            question for question in questions if question.divisiveness_score is not None
        ]
        if scored_questions:
            maximum_score = scored_questions[0].divisiveness_score
            minimum_score = scored_questions[-1].divisiveness_score
            score_range = maximum_score - minimum_score or 1
            for question in scored_questions:
                fraction = (question.divisiveness_score - minimum_score) / score_range
                question.divisiveness_hue = round(215 + 145 * fraction)

        terms = self._normalize(search).split()
        if not terms:
            return questions

        matches = []
        for question in questions:
            statement = self._normalize(question.display_text)
            if all(term in statement for term in terms):
                matches.append(question)
        return matches

    @staticmethod
    def _divisiveness_score(amounts):
        if len(amounts) < 2:
            return None

        maximum_amount = max((amount for amount in amounts if amount is not None), default=0)
        refusal_amount = max(10_000_000, 10 * maximum_amount)
        return pstdev(
            log10(1 + (refusal_amount if amount is None else amount)) for amount in amounts
        )

    @staticmethod
    def _normalize(text):
        text = normalize("NFD", text.casefold().replace("’", "'"))
        return "".join(character for character in text if category(character) != "Mn")
