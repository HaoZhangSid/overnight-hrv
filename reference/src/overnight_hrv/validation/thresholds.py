"""How well a one-number quality signal separates good from bad RMSSD values, with a check for
overfitting.

A signal flags a value when it is above a threshold. With few records, a threshold tuned on all of
them looks better than it is, so ``leave_one_out_flags`` picks the threshold without the record it
then judges.
"""

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class FlagCounts:
    """How many bad and how many good values a rule flags."""

    bad_flagged: int
    bad_total: int
    good_flagged: int
    good_total: int


def count_flags(flagged: Sequence[bool], bad: Sequence[bool]) -> FlagCounts:
    if len(flagged) != len(bad):
        raise ValueError("Expected one flag per value")
    pairs = list(zip(flagged, bad, strict=True))
    return FlagCounts(
        bad_flagged=sum(f and b for f, b in pairs),
        bad_total=sum(bad),
        good_flagged=sum(f and not b for f, b in pairs),
        good_total=len(bad) - sum(bad),
    )


def best_threshold(values: Sequence[float], bad: Sequence[bool]) -> float:
    """The threshold that maximises (bad flagged − good flagged) for the rule ``value > threshold``.

    Candidates are the midpoints between consecutive distinct values, plus one above the largest
    (flag nothing). Ties go to the candidate with fewer good values flagged, then to the higher
    threshold, so that the rule withholds as little as possible.
    """
    if len(values) != len(bad) or not values:
        raise ValueError("Expected one or more values, each with a bad/good label")
    distinct = sorted(set(values))
    candidates = [(a + b) / 2 for a, b in zip(distinct, distinct[1:], strict=False)]
    candidates.append(distinct[-1] + 1.0)

    def score(threshold: float) -> tuple[int, int, float]:
        counts = count_flags([v > threshold for v in values], bad)
        return (counts.bad_flagged - counts.good_flagged, -counts.good_flagged, threshold)

    return max(candidates, key=score)


def leave_one_out_thresholds(values: Sequence[float], bad: Sequence[bool]) -> list[float]:
    """For each value, the best threshold found on all the other values."""
    return [
        best_threshold(
            [v for j, v in enumerate(values) if j != i],
            [b for j, b in enumerate(bad) if j != i],
        )
        for i in range(len(values))
    ]


def leave_one_out_flags(values: Sequence[float], bad: Sequence[bool]) -> list[bool]:
    """For each value, whether it is flagged by the best threshold found on all the others."""
    thresholds = leave_one_out_thresholds(values, bad)
    return [value > threshold for value, threshold in zip(values, thresholds, strict=True)]
