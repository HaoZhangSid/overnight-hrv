"""RR interval artifact detection, as specified in docs/spec/artifact-detection.md."""

import math
from dataclasses import dataclass
from enum import StrEnum

import numpy as np
from numpy.typing import ArrayLike

from overnight_hrv.rr import validate_rr_intervals


class BeatStatus(StrEnum):
    """Label of one RR interval. The values match the Java enum constant names."""

    NORMAL = "NORMAL"
    OUT_OF_RANGE = "OUT_OF_RANGE"
    DEVIATES_FROM_LOCAL_MEDIAN = "DEVIATES_FROM_LOCAL_MEDIAN"

    @property
    def is_artifact(self) -> bool:
        return self is not BeatStatus.NORMAL


@dataclass(frozen=True)
class ArtifactDetectionParams:
    """Parameters of the artifact detection; the defaults are the ones in the spec."""

    min_plausible_millis: float = 300.0
    max_plausible_millis: float = 2000.0
    relative_threshold: float = 0.20
    window_radius: int = 5

    def __post_init__(self) -> None:
        if not (
            0 < self.min_plausible_millis < self.max_plausible_millis
            and math.isfinite(self.max_plausible_millis)
        ):
            raise ValueError("Plausible range must satisfy 0 < min < max")
        if not (self.relative_threshold > 0 and math.isfinite(self.relative_threshold)):
            raise ValueError("Relative threshold must be a finite number greater than zero")
        if self.window_radius < 1:
            raise ValueError("Window radius must be at least 1")


def detect_artifacts(
    rr_millis: ArrayLike, params: ArtifactDetectionParams | None = None
) -> list[BeatStatus]:
    """Label every RR interval as normal or as one kind of artifact.

    Returns one status per input interval, in input order. Intervals are only labelled, never
    removed or changed.
    """
    params = params or ArtifactDetectionParams()
    rr = validate_rr_intervals(rr_millis)

    in_range = (rr >= params.min_plausible_millis) & (rr <= params.max_plausible_millis)

    statuses = []
    for i in range(len(rr)):
        if not in_range[i]:
            statuses.append(BeatStatus.OUT_OF_RANGE)
        elif _deviates_from_local_median(rr, in_range, i, params):
            statuses.append(BeatStatus.DEVIATES_FROM_LOCAL_MEDIAN)
        else:
            statuses.append(BeatStatus.NORMAL)
    return statuses


def _deviates_from_local_median(
    rr: np.ndarray, in_range: np.ndarray, i: int, params: ArtifactDetectionParams
) -> bool:
    start = max(0, i - params.window_radius)
    end = min(len(rr), i + params.window_radius + 1)
    neighbour_indices = [j for j in range(start, end) if j != i and in_range[j]]
    if not neighbour_indices:
        return False

    local_median = float(np.median(rr[neighbour_indices]))
    return abs(float(rr[i]) - local_median) > params.relative_threshold * local_median
