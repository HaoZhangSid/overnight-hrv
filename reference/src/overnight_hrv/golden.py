"""Golden test vectors: inputs with the reference implementation's outputs.

Every other implementation (Java, later C) runs the same cases and must produce the same
results. Regenerate the files with ``python -m overnight_hrv.golden`` after changing an algorithm,
then review the diff: an unexpected change in expected outputs is a behaviour change.
"""

import dataclasses
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from overnight_hrv.artifacts import ArtifactDetectionParams, detect_artifacts
from overnight_hrv.rmssd import RmssdParams, calculate_rmssd
from overnight_hrv.synthetic import clean_night, with_extra_beat, with_missed_beat, with_spike

GOLDEN_DIR = Path(__file__).resolve().parents[3] / "golden"
GENERATED_BY = "python -m overnight_hrv.golden"
DEFAULT_DETECTION = ArtifactDetectionParams()
DEFAULT_RMSSD = RmssdParams()


def _rounded(rr_millis: np.ndarray | list[float]) -> list[float]:
    """Round to microseconds so the file stays readable; algorithms run on the rounded values."""
    return [round(float(value), 3) for value in rr_millis]


def _night_with_spikes(beat_count: int, spike_count: int, seed: int) -> list[float]:
    """A clean night with random spikes, so many local medians include artifacts."""
    rng = np.random.default_rng(seed)
    rr = clean_night(beat_count, seed=seed)
    spike_positions = rng.choice(len(rr), size=spike_count, replace=False)
    rr[spike_positions] = rng.uniform(200.0, 2600.0, size=spike_count)
    return _rounded(rr)


def _alternating(beat_count: int) -> list[float]:
    """800, 850, 800, ...: every successive difference is ±50 ms, so RMSSD is exactly 50 ms."""
    return [800.0 if i % 2 == 0 else 850.0 for i in range(beat_count)]


# Artifact detection ---------------------------------------------------------------------------


def _artifact_detection_inputs() -> list[tuple[str, list[float], ArtifactDetectionParams]]:
    return [
        ("spec worked example", [800, 810, 1600, 790, 805, 2500, 820], DEFAULT_DETECTION),
        ("empty", [], DEFAULT_DETECTION),
        ("single interval", [800], DEFAULT_DETECTION),
        ("single out of range interval", [250], DEFAULT_DETECTION),
        ("lower range bound is inclusive", [300, 300, 300], DEFAULT_DETECTION),
        ("upper range bound is inclusive", [2000, 2000, 2000], DEFAULT_DETECTION),
        ("just outside the range bounds", [299.999, 2000.001], DEFAULT_DETECTION),
        (
            "deviation exactly at threshold",
            [1000, 1200, 1000, 1000, 1201, 1000],
            DEFAULT_DETECTION,
        ),
        ("out of range neighbours ignored", [250, 900, 250], DEFAULT_DETECTION),
        ("even neighbour count median", [900, 1000, 1100, 1000], DEFAULT_DETECTION),
        ("clean night", _rounded(clean_night(400, seed=10)), DEFAULT_DETECTION),
        (
            "missed beat",
            _rounded(with_missed_beat(clean_night(300, seed=11), 150).rr_millis),
            DEFAULT_DETECTION,
        ),
        (
            "extra beat",
            _rounded(with_extra_beat(clean_night(300, seed=12), 150).rr_millis),
            DEFAULT_DETECTION,
        ),
        (
            "long spike",
            _rounded(with_spike(clean_night(300, seed=13), 0, 2500.0).rr_millis),
            DEFAULT_DETECTION,
        ),
        ("noisy night", _night_with_spikes(600, 30, seed=14), DEFAULT_DETECTION),
        (
            "custom parameters",
            _night_with_spikes(600, 30, seed=15),
            ArtifactDetectionParams(
                min_plausible_millis=400.0,
                max_plausible_millis=1500.0,
                relative_threshold=0.08,
                window_radius=3,
            ),
        ),
    ]


def build_artifact_detection_vectors() -> dict[str, Any]:
    cases = [
        {
            "name": name,
            "params": dataclasses.asdict(params),
            "rr_millis": rr_millis,
            "expected_statuses": [str(status) for status in detect_artifacts(rr_millis, params)],
        }
        for name, rr_millis, params in _artifact_detection_inputs()
    ]
    return {
        "description": "RR interval artifact detection, see docs/spec/artifact-detection.md",
        "spec_version": 1,
        "generated_by": GENERATED_BY,
        "cases": cases,
    }


# Overnight RMSSD ------------------------------------------------------------------------------


def _rmssd_inputs() -> list[tuple[str, list[float], ArtifactDetectionParams, RmssdParams]]:
    small = RmssdParams(min_valid_pairs=3)
    return [
        ("spec worked example", [800, 850, 800, 1600, 850, 800, 850], DEFAULT_DETECTION, small),
        ("empty", [], DEFAULT_DETECTION, DEFAULT_RMSSD),
        ("exact 50 ms", _alternating(1000), DEFAULT_DETECTION, DEFAULT_RMSSD),
        (
            "exact 50 ms with a missed beat",
            _rounded(with_missed_beat(np.array(_alternating(1000)), 500).rr_millis),
            DEFAULT_DETECTION,
            DEFAULT_RMSSD,
        ),
        (
            "limits are inclusive",
            [800, 850, 800, 850, 2500],
            DEFAULT_DETECTION,
            RmssdParams(min_valid_pairs=3, min_normal_ratio=0.8),
        ),
        (
            "too few valid pairs",
            _rounded(clean_night(100, seed=20)),
            DEFAULT_DETECTION,
            DEFAULT_RMSSD,
        ),
        (
            "too many artifacts",
            _night_with_spikes(600, 200, seed=21),
            DEFAULT_DETECTION,
            DEFAULT_RMSSD,
        ),
        ("clean night", _rounded(clean_night(2000, seed=22)), DEFAULT_DETECTION, DEFAULT_RMSSD),
        ("noisy night", _night_with_spikes(2000, 100, seed=23), DEFAULT_DETECTION, DEFAULT_RMSSD),
        (
            "custom parameters",
            _night_with_spikes(1000, 50, seed=24),
            ArtifactDetectionParams(relative_threshold=0.15, window_radius=4),
            RmssdParams(min_valid_pairs=500, min_normal_ratio=0.9),
        ),
    ]


def build_rmssd_vectors() -> dict[str, Any]:
    cases = []
    for name, rr_millis, detection_params, rmssd_params in _rmssd_inputs():
        statuses = detect_artifacts(rr_millis, detection_params)
        result = calculate_rmssd(rr_millis, statuses, rmssd_params)
        expected = dataclasses.asdict(result)
        expected["status"] = str(result.status)
        cases.append(
            {
                "name": name,
                "detection_params": dataclasses.asdict(detection_params),
                "rmssd_params": dataclasses.asdict(rmssd_params),
                "rr_millis": rr_millis,
                "expected": expected,
            }
        )
    return {
        "description": "Overnight RMSSD after artifact detection, see docs/spec/overnight-rmssd.md",
        "spec_version": 1,
        "generated_by": GENERATED_BY,
        "rmssd_relative_tolerance": 1e-12,
        "cases": cases,
    }


# Files ----------------------------------------------------------------------------------------

GOLDEN_FILES: dict[str, Callable[[], dict[str, Any]]] = {
    "artifact-detection.json": build_artifact_detection_vectors,
    "rmssd.json": build_rmssd_vectors,
}


def render(vectors: dict[str, Any]) -> str:
    return json.dumps(vectors, indent=2) + "\n"


def main() -> None:
    GOLDEN_DIR.mkdir(exist_ok=True)
    for file_name, build in GOLDEN_FILES.items():
        path = GOLDEN_DIR / file_name
        path.write_text(render(build()), encoding="utf-8", newline="\n")
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
