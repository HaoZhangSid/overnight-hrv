"""Status explanation, as specified in docs/spec/status-explanation.md."""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from overnight_hrv.baseline import (
    BaselineAssessment,
    BaselineStatus,
    LogBaseline,
    classify,
    require_strictly_increasing_dates,
)


class ExplanationReason(StrEnum):
    """Why tonight has its status. The values match the Java enum constant names."""

    NOT_MEASURED = "NOT_MEASURED"
    STILL_LEARNING = "STILL_LEARNING"
    FIRST_COMPARISON = "FIRST_COMPARISON"
    UNCHANGED = "UNCHANGED"
    VALUE_MOVED = "VALUE_MOVED"
    BASELINE_MOVED = "BASELINE_MOVED"
    VALUE_AND_BASELINE_MOVED = "VALUE_AND_BASELINE_MOVED"


@dataclass(frozen=True)
class StatusExplanation:
    """The reason for one night's status, and the previous comparable night it was compared with."""

    date: date
    status: BaselineStatus
    reason: ExplanationReason
    compared_with_date: date | None = None
    previous_status: BaselineStatus | None = None
    status_on_previous_baseline: BaselineStatus | None = None


_COMPARABLE = {
    BaselineStatus.BELOW_NORMAL,
    BaselineStatus.WITHIN_NORMAL,
    BaselineStatus.ABOVE_NORMAL,
}


def explain_status_changes(assessments: Sequence[BaselineAssessment]) -> list[StatusExplanation]:
    """Explain every assessment, comparing it with the previous comparable night.

    Unmeasured nights are skipped. A learning night means the baseline started over, so the next
    established night has no previous comparable night.
    """
    require_strictly_increasing_dates(assessments)
    explanations = []
    previous: BaselineAssessment | None = None
    for tonight in assessments:
        explanations.append(_explain(tonight, previous))
        if tonight.status is BaselineStatus.BASELINE_LEARNING:
            previous = None
        elif tonight.status in _COMPARABLE:
            previous = tonight
    return explanations


def _explain(tonight: BaselineAssessment, previous: BaselineAssessment | None) -> StatusExplanation:
    if tonight.status is BaselineStatus.NO_MEASUREMENT:
        return StatusExplanation(tonight.date, tonight.status, ExplanationReason.NOT_MEASURED)
    if tonight.status is BaselineStatus.BASELINE_LEARNING:
        return StatusExplanation(tonight.date, tonight.status, ExplanationReason.STILL_LEARNING)
    if previous is None:
        return StatusExplanation(tonight.date, tonight.status, ExplanationReason.FIRST_COMPARISON)
    if tonight.status is previous.status:
        return StatusExplanation(
            tonight.date,
            tonight.status,
            ExplanationReason.UNCHANGED,
            previous.date,
            previous.status,
        )

    counterfactual = classify(math.log(tonight.rmssd_millis), _log_range(previous))
    # The statuses differ here, so the order of the next two checks does not change the result.
    if counterfactual is tonight.status:
        reason = ExplanationReason.VALUE_MOVED
    elif counterfactual is previous.status:
        reason = ExplanationReason.BASELINE_MOVED
    else:
        reason = ExplanationReason.VALUE_AND_BASELINE_MOVED
    return StatusExplanation(
        tonight.date, tonight.status, reason, previous.date, previous.status, counterfactual
    )


def _log_range(night: BaselineAssessment) -> LogBaseline:
    # A comparable night always has a baseline, so these values are never None.
    return LogBaseline(
        mean=math.log(night.typical_millis),
        lower=math.log(night.lower_millis),
        upper=math.log(night.upper_millis),
    )


def distance_to_previous_boundary(
    tonight: BaselineAssessment, previous: BaselineAssessment
) -> float | None:
    """Distance in ln(RMSSD) between tonight and the nearer boundary of the previous night's range.

    Used by the golden test generator to keep the counterfactual comparison clear of boundaries.
    """
    if tonight.rmssd_millis is None or previous.status not in _COMPARABLE:
        return None
    x = math.log(tonight.rmssd_millis)
    previous_range = _log_range(previous)
    return min(abs(x - previous_range.lower), abs(x - previous_range.upper))
