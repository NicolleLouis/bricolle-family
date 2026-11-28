from dataclasses import dataclass

from righteous_mind.questions import SCENARIO_PAIRS


@dataclass(frozen=True)
class MoralScore:
    contributions: tuple[int, ...]

    @property
    def total(self):
        return sum(self.contributions)

    @classmethod
    def from_answers(cls, answers):
        pair_count = len(SCENARIO_PAIRS)
        return cls(tuple(
            pair.score_weight * (first + 2 * (second - first))
            for pair, first, second in zip(SCENARIO_PAIRS, answers[:pair_count], answers[pair_count:], strict=True)
        ))
