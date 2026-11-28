from django.db.models import Exists, OuterRef

from pour_combien.models import Answer, Question
from pour_combien.services.question_divisiveness import QuestionDivisiveness


class QuestionQueue:
    def __init__(self, participant):
        self.participant = participant

    def next_question(self):
        answered = Answer.objects.filter(
            question=OuterRef("pk"), participant=self.participant
        )
        unanswered_questions = Question.objects.filter(~Exists(answered)).order_by("created_at", "pk")
        return max(
            QuestionDivisiveness.with_scores(unanswered_questions),
            key=lambda question: (
                question.divisiveness_score is not None,
                question.divisiveness_score,
            ),
            default=None,
        )

    def submit(self, question, amount):
        Answer.objects.get_or_create(
            question=question, participant=self.participant, defaults={"amount": amount}
        )
