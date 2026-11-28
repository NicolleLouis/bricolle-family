from dataclasses import dataclass
from decimal import Decimal
from math import log1p


@dataclass(frozen=True)
class Participant:
    name: str
    amount: Decimal | None
    is_current_user: bool
    position: float | None


@dataclass(frozen=True)
class ResultBoard:
    participants: list[Participant]
    refusals: list[Participant]
    maximum: Decimal

    @classmethod
    def for_question(cls, question, viewer):
        answers = list(
            question.answers.select_related("participant").order_by("amount", "participant_id")
        )
        amounts = [answer.amount for answer in answers if answer.amount is not None]
        maximum = max(amounts, default=Decimal("0")) or Decimal("1")
        axis_length = log1p(maximum)

        participants, refusals = [], []
        for answer in answers:
            user = answer.participant
            amount = answer.amount
            participant = Participant(
                name=user.get_full_name() or user.get_username(),
                amount=amount,
                is_current_user=user.pk == viewer.pk,
                position=None if amount is None else 100 * log1p(amount) / axis_length,
            )
            if amount is None:
                refusals.append(participant)
            else:
                participants.append(participant)

        return cls(participants, refusals, maximum)
