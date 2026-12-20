"""Personal RMSSD baseline, as specified in docs/spec/personal-baseline.md."""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

import numpy as np


class BaselineStatus(StrEnum):
    """How tonight compares with the baseline. The values match the Java enum constant names."""

    NO_MEASUREMENT = "NO_MEASUREMENT"
    BASELINE_LEARNING = "BASELINE_LEARNING"
    BELOW_NORMAL = "BELOW_NORMAL"
    WITHIN_NORMAL = "WITHIN_NORMAL"
    ABOVE_NORMAL = "ABOVE_NORMAL"


@dataclass(frozen=True)
class NightlyRmssd:
    """One night's date and its overnight RMSSD, or ``None`` when it was not measured."""

    date: date
    rmssd_millis: float | None

    def __post_init__(self) -> None:
        if self.rmssd_millis is not None and not (
            math.isfinite(self.rmssd_millis) and self.rmssd_millis > 0
        ):
            raise ValueError(f"RMSSD must be finite and positive, but was {self.rmssd_millis}")


@dataclass(frozen=True)
class BaselineParams:
    """Parameters of the baseline; the defaults are the ones in the spec."""

    window_days: int = 28
    min_baseline_nights: int = 7
    normal_range_width_sd: float = 1.0

    def __post_init__(self) -> None:
        if self.window_days < 1:
            raise ValueError("Window must be at least 1 day")
        if self.min_baseline_nights < 2:
            raise ValueError("At least 2 baseline nights are needed for a standard deviation")
        if self.min_baseline_nights > self.window_days:
            raise ValueError("Minimum baseline nights cannot exceed the window length")
        if not (self.normal_range_width_sd > 0 and math.isfinite(self.normal_range_width_sd)):
            raise ValueError("Normal range width must be a finite number greater than zero")


@dataclass(frozen=True)
class BaselineAssessment:
    """How one night compares with the person's baseline."""

    date: date
    status: BaselineStatus
    rmssd_millis: float | None
    baseline_night_count: int
    typical_millis: float | None
    lower_millis: float | None
    upper_millis: float | None
    relative_deviation: float | None


# LogBaseline, classify and require_strictly_increasing_dates are shared with the status
# explanation step in this package, so they have no leading underscore. They are not exported.


@dataclass(frozen=True)
class LogBaseline:
    """A baseline in ln(RMSSD): its mean and the normal range boundaries."""

    mean: float
    lower: float
    upper: float


def assess_baseline(
    nights: Sequence[NightlyRmssd], params: BaselineParams | None = None
) -> list[BaselineAssessment]:
    """Assess every night against the baseline built from the nights before it."""
    params = params or BaselineParams()
    require_strictly_increasing_dates(nights)
    return [_assess(night, nights[:index], params) for index, night in enumerate(nights)]


def _assess(
    night: NightlyRmssd, earlier: Sequence[NightlyRmssd], params: BaselineParams
) -> BaselineAssessment:
    window_start = night.date - timedelta(days=params.window_days)
    window_logs = [
        math.log(n.rmssd_millis)
        for n in earlier
        if n.rmssd_millis is not None and n.date >= window_start
    ]
    baseline = (
        _log_baseline(window_logs, params.normal_range_width_sd)
        if len(window_logs) >= params.min_baseline_nights
        else None
    )

    rmssd = night.rmssd_millis
    if rmssd is None:
        status = BaselineStatus.NO_MEASUREMENT
    elif baseline is None:
        status = BaselineStatus.BASELINE_LEARNING
    else:
        status = classify(math.log(rmssd), baseline)

    if baseline is None:
        typical = lower = upper = None
    else:
        typical, lower, upper = (
            math.exp(v) for v in (baseline.mean, baseline.lower, baseline.upper)
        )
    return BaselineAssessment(
        date=night.date,
        status=status,
        rmssd_millis=rmssd,
        baseline_night_count=len(window_logs),
        typical_millis=typical,
        lower_millis=lower,
        upper_millis=upper,
        relative_deviation=(
            rmssd / typical - 1 if rmssd is not None and typical is not None else None
        ),
    )


def _log_baseline(logs: list[float], width_sd: float) -> LogBaseline:
    values = np.array(logs)
    mean = float(np.mean(values))
    sd = float(np.std(values, ddof=1))
    return LogBaseline(mean=mean, lower=mean - width_sd * sd, upper=mean + width_sd * sd)


def classify(log_rmssd: float, baseline: LogBaseline) -> BaselineStatus:
    """Compare tonight's ln(RMSSD) with the normal range; the boundaries count as within."""
    if log_rmssd < baseline.lower:
        return BaselineStatus.BELOW_NORMAL
    if log_rmssd > baseline.upper:
        return BaselineStatus.ABOVE_NORMAL
    return BaselineStatus.WITHIN_NORMAL


def require_strictly_increasing_dates(
    nights: Sequence[NightlyRmssd] | Sequence[BaselineAssessment],
) -> None:
    """Raise ValueError unless every night's date is later than the one before it."""
    for previous, current in zip(nights, nights[1:], strict=False):
        if current.date <= previous.date:
            raise ValueError(
                f"Nights must be in strictly increasing date order, but {current.date} "
                f"follows {previous.date}"
            )


def distance_to_nearest_boundary(night: BaselineAssessment) -> float | None:
    """Distance in ln(RMSSD) between tonight and the nearer normal range boundary.

    Used by the golden test generator to keep cases clear of boundaries, where math libraries
    could disagree in the last bit.
    """
    if night.rmssd_millis is None or night.lower_millis is None or night.upper_millis is None:
        return None
    x = math.log(night.rmssd_millis)
    return min(abs(x - math.log(night.lower_millis)), abs(x - math.log(night.upper_millis)))
