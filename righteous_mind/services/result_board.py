from dataclasses import dataclass

from django.db.models import Count, Q

from righteous_mind.models import GlobalResultRating, SurveyResponse
from righteous_mind.questions import QUESTIONS
from righteous_mind.services.moral_score import MoralScore


@dataclass(frozen=True)
class RatingOption:
    value: str
    label: str
    vote_count: int
    selected: bool


@dataclass(frozen=True)
class Participant:
    response_id: int
    name: str
    score: int
    is_current_user: bool
    position: float


class ResultBoard:
    def __init__(self, survey):
        self.survey = survey

    def participants(self):
        if not self.survey.is_complete:
            return []

        responses = self._completed_responses().select_related("user")
        scored_responses = [(response, MoralScore.from_answers(response.answers).total) for response in responses]
        if not scored_responses:
            return []

        minimum_score = min(score for _, score in scored_responses)
        maximum_score = max(score for _, score in scored_responses)
        score_range = maximum_score - minimum_score
        participants = [
            Participant(
                response_id=response.pk,
                name=response.user.get_full_name() or response.user.get_username(),
                score=score,
                is_current_user=response.pk == self.survey.response.pk,
                position=100 * (score - minimum_score) / score_range if score_range else 50.0,
            )
            for response, score in scored_responses
        ]
        return sorted(participants, key=lambda participant: (
            participant.score, participant.name.casefold(), participant.response_id,
        ))

    def rating_options(self):
        if not self.survey.is_complete:
            return ()

        votes = GlobalResultRating.objects.values("choice").annotate(
            total=Count("pk"),
            personal_vote=Count("pk", filter=Q(voter=self.survey.response)),
        )
        totals_by_choice = {vote["choice"]: (vote["total"], vote["personal_vote"] > 0) for vote in votes}
        choices = ((GlobalResultRating.Choice.TRUE, "Oui"), (GlobalResultRating.Choice.FALSE, "Non"))
        return tuple(RatingOption(choice, label, *totals_by_choice.get(choice, (0, False))) for choice, label in choices)

    def rate(self, choice):
        if not self.survey.is_complete:
            return False
        GlobalResultRating.objects.update_or_create(
            voter=self.survey.response,
            defaults={"choice": GlobalResultRating.Choice(choice)},
        )
        return True

    @staticmethod
    def _completed_responses():
        question_count = len(QUESTIONS)
        return SurveyResponse.objects.filter(**{
            f"answers__{question_count - 1}__isnull": False,
            f"answers__{question_count}__isnull": True,
        })
