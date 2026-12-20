"""Python reference implementation of the overnight HRV algorithms.

This package is deliberately simple and readable. It plays the role of a data scientist's
prototype: the Java library must reproduce its results, checked through golden test vectors.
"""

from overnight_hrv.artifacts import ArtifactDetectionParams, BeatStatus, detect_artifacts
from overnight_hrv.baseline import (
    BaselineAssessment,
    BaselineParams,
    BaselineStatus,
    NightlyRmssd,
    assess_baseline,
)
from overnight_hrv.explanation import (
    ExplanationReason,
    StatusExplanation,
    explain_status_changes,
)
from overnight_hrv.rmssd import RmssdParams, RmssdResult, RmssdStatus, calculate_rmssd
from overnight_hrv.rr import validate_rr_intervals

__all__ = [
    "ArtifactDetectionParams",
    "BaselineAssessment",
    "BaselineParams",
    "BaselineStatus",
    "BeatStatus",
    "ExplanationReason",
    "NightlyRmssd",
    "RmssdParams",
    "RmssdResult",
    "RmssdStatus",
    "StatusExplanation",
    "assess_baseline",
    "calculate_rmssd",
    "detect_artifacts",
    "explain_status_changes",
    "validate_rr_intervals",
]
