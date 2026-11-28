from django.db.models import Exists, OuterRef

from pour_combien.models import Answer, Question


class QuestionQueue:
    def __init__(self, participant):
        self.participant = participant

    def next_question(self):
        answered = Answer.objects.filter(
            question=OuterRef("pk"), participant=self.participant
        )
        return Question.objects.filter(~Exists(answered)).order_by("created_at", "pk").first()

    def submit(self, question, amount):
        Answer.objects.get_or_create(
            question=question, participant=self.participant, defaults={"amount": amount}
        )
