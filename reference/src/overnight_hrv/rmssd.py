"""Overnight RMSSD, as specified in docs/spec/overnight-rmssd.md."""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

import numpy as np
from numpy.typing import ArrayLike

from overnight_hrv.artifacts import BeatStatus
from overnight_hrv.rr import validate_rr_intervals


class RmssdStatus(StrEnum):
    """Whether an RMSSD value could be computed. The values match the Java enum constant names."""

    OK = "OK"
    TOO_FEW_VALID_PAIRS = "TOO_FEW_VALID_PAIRS"
    TOO_MANY_ARTIFACTS = "TOO_MANY_ARTIFACTS"


@dataclass(frozen=True)
class RmssdParams:
    """Parameters of the RMSSD calculation; the defaults are the ones in the spec."""

    min_valid_pairs: int = 250
    min_normal_ratio: float = 0.80

    def __post_init__(self) -> None:
        if self.min_valid_pairs < 1:
            raise ValueError("Minimum number of valid pairs must be at least 1")
        if not 0 <= self.min_normal_ratio <= 1:
            raise ValueError("Minimum normal ratio must be between 0 and 1")


@dataclass(frozen=True)
class RmssdResult:
    """The RMSSD of one night, or the reason it was withheld, plus the data behind it."""

    status: RmssdStatus
    rmssd_millis: float | None
    interval_count: int
    normal_count: int
    normal_ratio: float
    valid_pair_count: int


def calculate_rmssd(
    rr_millis: ArrayLike,
    statuses: Sequence[BeatStatus],
    params: RmssdParams | None = None,
) -> RmssdResult:
    """Compute RMSSD over adjacent pairs of normal intervals.

    ``statuses`` holds one artifact detection status per interval. The RMSSD value is ``None``
    unless the status is ``OK``.
    """
    params = params or RmssdParams()
    rr = validate_rr_intervals(rr_millis)
    if len(statuses) != len(rr):
        raise ValueError(f"Expected {len(rr)} statuses, one per interval, but got {len(statuses)}")

    normal = np.array([status is BeatStatus.NORMAL for status in statuses], dtype=bool)
    both_normal = normal[:-1] & normal[1:]
    differences = np.diff(rr)[both_normal]

    interval_count = len(rr)
    normal_count = int(normal.sum())
    normal_ratio = normal_count / interval_count if interval_count else 0.0
    valid_pair_count = len(differences)

    if valid_pair_count < params.min_valid_pairs:
        status = RmssdStatus.TOO_FEW_VALID_PAIRS
    elif normal_ratio < params.min_normal_ratio:
        status = RmssdStatus.TOO_MANY_ARTIFACTS
    else:
        status = RmssdStatus.OK

    rmssd = (
        math.sqrt(float(np.sum(differences * differences)) / valid_pair_count)
        if status is RmssdStatus.OK
        else None
    )
    return RmssdResult(
        status=status,
        rmssd_millis=rmssd,
        interval_count=interval_count,
        normal_count=normal_count,
        normal_ratio=normal_ratio,
        valid_pair_count=valid_pair_count,
    )
