"""Python reference implementation of the overnight HRV algorithms.

This package is deliberately simple and readable. It plays the role of a data scientist's
prototype: the Java library must reproduce its results, checked through golden test vectors.
"""

from overnight_hrv.artifacts import ArtifactDetectionParams, BeatStatus, detect_artifacts
from overnight_hrv.rr import validate_rr_intervals

__all__ = [
    "ArtifactDetectionParams",
    "BeatStatus",
    "detect_artifacts",
    "validate_rr_intervals",
]
