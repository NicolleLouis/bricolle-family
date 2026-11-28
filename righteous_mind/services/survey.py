from dataclasses import dataclass

from righteous_mind.models import SurveyResponse
from righteous_mind.questions import ANSWER_CHOICES, QUESTIONS, SCENARIO_PAIRS
from righteous_mind.services.moral_score import MoralScore


@dataclass(frozen=True)
class PairResult:
    foundation: str
    first_title: str
    first_answer: str
    second_title: str
    second_answer: str
    difference: int
    score_contribution: int


@dataclass(frozen=True)
class SurveyResult:
    pairs: tuple[PairResult, ...]
    first_total: int
    second_total: int
    moral_score: int


class Survey:
    def __init__(self, user):
        self.user = user
        self.response = SurveyResponse.objects.filter(user=user).first()

    @property
    def answers(self):
        return self.response.answers if self.response else []

    @property
    def is_complete(self):
        return len(self.answers) == len(QUESTIONS)

    def submit(self, question_number, answer):
        previous_answers = self.answers
        if self.is_complete or question_number != len(previous_answers) + 1:
            return
        if answer not in dict(ANSWER_CHOICES):
            raise ValueError("Unknown survey answer")

        response = self.response
        if response is None:
            response, _ = SurveyResponse.objects.get_or_create(user=self.user)

        # A concurrent submission may already have advanced this account.
        self._replace_answers(response, previous_answers, [*previous_answers, answer])

    def restart(self):
        if self.is_complete:
            self._replace_answers(self.response, self.answers, [])

    def result(self):
        if not self.is_complete:
            return None

        labels = dict(ANSWER_CHOICES)
        pair_count = len(SCENARIO_PAIRS)
        first_answers = self.answers[:pair_count]
        second_answers = self.answers[pair_count:]
        score = MoralScore.from_answers(self.answers)
        pairs = tuple(
            PairResult(
                foundation=pair.foundation,
                first_title=pair.first.title,
                first_answer=labels[first_answer],
                second_title=pair.second.title,
                second_answer=labels[second_answer],
                difference=second_answer - first_answer,
                score_contribution=contribution,
            )
            for pair, first_answer, second_answer, contribution in zip(
                SCENARIO_PAIRS, first_answers, second_answers, score.contributions,
            )
        )
        return SurveyResult(pairs, sum(first_answers), sum(second_answers), score.total)

    def _replace_answers(self, response, previous_answers, updated_answers):
        if SurveyResponse.objects.filter(pk=response.pk, answers=previous_answers).update(answers=updated_answers):
            response.answers = updated_answers
            self.response = response
