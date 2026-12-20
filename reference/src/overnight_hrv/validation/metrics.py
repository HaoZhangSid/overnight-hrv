"""Agreement and error measures for comparing the detector with reference labels."""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike


@dataclass(frozen=True)
class ConfusionCounts:
    """Counts of a binary classification against a reference. "Positive" means "flagged"."""

    true_positive: int = 0
    false_positive: int = 0
    false_negative: int = 0
    true_negative: int = 0

    def __add__(self, other: "ConfusionCounts") -> "ConfusionCounts":
        return ConfusionCounts(
            self.true_positive + other.true_positive,
            self.false_positive + other.false_positive,
            self.false_negative + other.false_negative,
            self.true_negative + other.true_negative,
        )

    @property
    def sensitivity(self) -> float | None:
        """Share of the reference positives that were flagged; ``None`` if there were none."""
        return _ratio(self.true_positive, self.true_positive + self.false_negative)

    @property
    def specificity(self) -> float | None:
        """Share of the reference negatives that were not flagged; ``None`` if there were none."""
        return _ratio(self.true_negative, self.true_negative + self.false_positive)

    @property
    def positive_predictive_value(self) -> float | None:
        """Share of the flagged items that are reference positives; ``None`` if none was flagged."""
        return _ratio(self.true_positive, self.true_positive + self.false_positive)


def confusion_counts(flagged: ArrayLike, reference_positive: ArrayLike) -> ConfusionCounts:
    """Compare two boolean sequences of the same length, item by item."""
    flagged = np.asarray(flagged, dtype=bool)
    reference_positive = np.asarray(reference_positive, dtype=bool)
    if flagged.shape != reference_positive.shape:
        raise ValueError(f"Shapes differ: {flagged.shape} and {reference_positive.shape}")
    return ConfusionCounts(
        true_positive=int(np.sum(flagged & reference_positive)),
        false_positive=int(np.sum(flagged & ~reference_positive)),
        false_negative=int(np.sum(~flagged & reference_positive)),
        true_negative=int(np.sum(~flagged & ~reference_positive)),
    )


def rmssd_over_usable_pairs(rr_millis: ArrayLike, usable: ArrayLike) -> float | None:
    """RMSSD over successive differences whose two intervals are both usable.

    The same pairing rule as ``calculate_rmssd``, but with any labels and without quality gates.
    ``None`` when there is no such pair.
    """
    rr = np.asarray(rr_millis, dtype=np.float64)
    usable = np.asarray(usable, dtype=bool)
    differences = np.diff(rr)[usable[:-1] & usable[1:]]
    if len(differences) == 0:
        return None
    return math.sqrt(float(np.mean(differences * differences)))


def relative_error(estimate: float | None, reference: float | None) -> float | None:
    """``(estimate - reference) / reference``, or ``None`` if either value is missing."""
    if estimate is None or reference is None or reference == 0:
        return None
    return (estimate - reference) / reference


@dataclass(frozen=True)
class Spread:
    """Median and interquartile range of a set of values."""

    count: int
    median: float | None
    lower_quartile: float | None
    upper_quartile: float | None


def spread(values: Sequence[float | None]) -> Spread:
    """Median and quartiles of the values that are present; missing values are skipped.

    Quartiles use NumPy's default (linear interpolation between the closest ranks).
    """
    present = [value for value in values if value is not None]
    if not present:
        return Spread(count=0, median=None, lower_quartile=None, upper_quartile=None)
    q1, median, q3 = np.percentile(present, [25, 50, 75])
    return Spread(
        count=len(present), median=float(median), lower_quartile=float(q1), upper_quartile=float(q3)
    )


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None
