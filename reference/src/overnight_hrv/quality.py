"""Candidate quality signals that do not rely only on the detector's labels.

Prototype for docs/spec/proposals/quality-signal.md; not part of the spec, and nothing in
``rmssd.py`` uses it. Every function is pure and returns ``None`` when its value is undefined.
"""

import math
from collections.abc import Sequence

import numpy as np
from numpy.typing import ArrayLike

from overnight_hrv.artifacts import BeatStatus
from overnight_hrv.rr import validate_rr_intervals

MAD_TO_SD = 1.4826
"""Scales the median absolute deviation to the standard deviation of normally distributed data."""


def robust_scale(values: ArrayLike) -> float | None:
    """``1.4826 * median(|x - median(x)|)``: a standard deviation estimate that ignores outliers."""
    x = np.asarray(values, dtype=float)
    if x.size == 0:
        return None
    return MAD_TO_SD * float(np.median(np.abs(x - np.median(x))))


def agreement_ratio(rmssd_millis: float, rr_millis: ArrayLike) -> float | None:
    """C1: the RMSSD divided by the robust scale of all raw successive differences.

    The denominator uses no labels and is almost insensitive to a few missed artifacts, which
    raise the RMSSD much more.
    """
    scale = robust_scale(np.diff(validate_rr_intervals(rr_millis)))
    return _ratio(rmssd_millis, scale)


def tail_weight(
    rmssd_millis: float, rr_millis: ArrayLike, statuses: Sequence[BeatStatus]
) -> float | None:
    """C2: the RMSSD divided by the robust scale of the differences it was computed from."""
    rr = validate_rr_intervals(rr_millis)
    if len(statuses) != len(rr):
        raise ValueError(f"Expected {len(rr)} statuses, one per interval, but got {len(statuses)}")
    normal = np.array([status is BeatStatus.NORMAL for status in statuses], dtype=bool)
    differences = np.diff(rr)[normal[:-1] & normal[1:]]
    return _ratio(rmssd_millis, robust_scale(differences))


def irregularity(rr_millis: ArrayLike) -> float | None:
    """C3: the robust scale of all raw successive differences, relative to the median interval."""
    rr = validate_rr_intervals(rr_millis)
    if rr.size < 2:
        return None
    return _ratio(robust_scale(np.diff(rr)), float(np.median(rr)))


def _ratio(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or denominator is None or denominator == 0:
        return None
    value = numerator / denominator
    return value if math.isfinite(value) else None
