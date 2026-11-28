from unicodedata import category, normalize

from django.db.models import Count

from pour_combien.models import Question


class QuestionHistory:
    def questions(self, search):
        questions = Question.objects.annotate(answer_count=Count("answers")).order_by(
            "-created_at", "-pk"
        )
        terms = self._normalize(search).split()
        if not terms:
            return questions

        matches = []
        for question in questions.iterator():
            statement = self._normalize(question.display_text)
            if all(term in statement for term in terms):
                matches.append(question)
        return matches

    @staticmethod
    def _normalize(text):
        text = normalize("NFD", text.casefold().replace("’", "'"))
        return "".join(character for character in text if category(character) != "Mn")
