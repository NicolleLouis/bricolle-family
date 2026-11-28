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
    minimum: Decimal
    maximum: Decimal

    @classmethod
    def for_question(cls, question, viewer):
        answers = list(
            question.answers.select_related("participant").order_by("amount", "participant_id")
        )
        amounts = [answer.amount for answer in answers if answer.amount is not None]
        minimum = min(amounts, default=Decimal("0"))
        maximum = max(amounts, default=minimum)
        scale_origin = 1 + minimum
        axis_length = log1p((maximum - minimum) / scale_origin)

        participants, refusals = [], []
        for answer in answers:
            user = answer.participant
            amount = answer.amount
            position = None
            if amount is not None:
                distance = log1p((amount - minimum) / scale_origin)
                position = 100 * (distance / axis_length) if axis_length else 0.0
            participant = Participant(
                name=user.get_full_name() or user.get_username(),
                amount=amount,
                is_current_user=user.pk == viewer.pk,
                position=position,
            )
            if amount is None:
                refusals.append(participant)
            else:
                participants.append(participant)

        return cls(participants, refusals, minimum, maximum)
