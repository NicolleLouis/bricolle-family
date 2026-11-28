from unicodedata import category, normalize

from pour_combien.models import Question
from pour_combien.services.question_divisiveness import QuestionDivisiveness


class QuestionHistory:
    def questions(self, search):
        questions = QuestionDivisiveness.with_scores(Question.objects.all())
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
    def _normalize(text):
        text = normalize("NFD", text.casefold().replace("’", "'"))
        return "".join(character for character in text if category(character) != "Mn")
