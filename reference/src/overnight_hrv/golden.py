"""Golden test vectors: inputs with the reference implementation's outputs.

Every other implementation (Java, later C) runs the same cases and must produce identical
results. Regenerate the files with ``python -m overnight_hrv.golden`` after changing an algorithm,
then review the diff: an unexpected change in expected outputs is a behaviour change.
"""

import dataclasses
import json
from pathlib import Path
from typing import Any

import numpy as np

from overnight_hrv.artifacts import ArtifactDetectionParams, detect_artifacts
from overnight_hrv.synthetic import clean_night, with_extra_beat, with_missed_beat, with_spike

GOLDEN_DIR = Path(__file__).resolve().parents[3] / "golden"
ARTIFACT_DETECTION_FILE = GOLDEN_DIR / "artifact-detection.json"
SPEC_VERSION = 1


def _rounded(rr_millis: np.ndarray | list[float]) -> list[float]:
    """Round to microseconds so the file stays readable; detection runs on the rounded values."""
    return [round(float(value), 3) for value in rr_millis]


def _noisy_night(seed: int) -> list[float]:
    """A clean night with about 5 % random spikes, so many local medians include artifacts."""
    rng = np.random.default_rng(seed)
    rr = clean_night(600, seed=seed)
    spike_positions = rng.choice(len(rr), size=30, replace=False)
    rr[spike_positions] = rng.uniform(200.0, 2600.0, size=30)
    return _rounded(rr)


def _artifact_detection_inputs() -> list[tuple[str, list[float], ArtifactDetectionParams]]:
    defaults = ArtifactDetectionParams()
    return [
        ("spec worked example", [800, 810, 1600, 790, 805, 2500, 820], defaults),
        ("empty", [], defaults),
        ("single interval", [800], defaults),
        ("single out of range interval", [250], defaults),
        ("lower range bound is inclusive", [300, 300, 300], defaults),
        ("upper range bound is inclusive", [2000, 2000, 2000], defaults),
        ("just outside the range bounds", [299.999, 2000.001], defaults),
        ("deviation exactly at threshold", [1000, 1200, 1000, 1000, 1201, 1000], defaults),
        ("out of range neighbours ignored", [250, 900, 250], defaults),
        ("even neighbour count median", [900, 1000, 1100, 1000], defaults),
        ("clean night", _rounded(clean_night(400, seed=10)), defaults),
        (
            "missed beat",
            _rounded(with_missed_beat(clean_night(300, seed=11), 150).rr_millis),
            defaults,
        ),
        (
            "extra beat",
            _rounded(with_extra_beat(clean_night(300, seed=12), 150).rr_millis),
            defaults,
        ),
        (
            "long spike",
            _rounded(with_spike(clean_night(300, seed=13), 0, 2500.0).rr_millis),
            defaults,
        ),
        ("noisy night", _noisy_night(seed=14), defaults),
        (
            "custom parameters",
            _noisy_night(seed=15),
            ArtifactDetectionParams(
                min_plausible_millis=400.0,
                max_plausible_millis=1500.0,
                relative_threshold=0.08,
                window_radius=3,
            ),
        ),
    ]


def build_artifact_detection_vectors() -> dict[str, Any]:
    cases = []
    for name, rr_millis, params in _artifact_detection_inputs():
        cases.append(
            {
                "name": name,
                "params": dataclasses.asdict(params),
                "rr_millis": rr_millis,
                "expected_statuses": [
                    str(status) for status in detect_artifacts(rr_millis, params)
                ],
            }
        )
    return {
        "description": "RR interval artifact detection, see docs/spec/artifact-detection.md",
        "spec_version": SPEC_VERSION,
        "generated_by": "python -m overnight_hrv.golden",
        "cases": cases,
    }


def render(vectors: dict[str, Any]) -> str:
    return json.dumps(vectors, indent=2) + "\n"


def main() -> None:
    GOLDEN_DIR.mkdir(exist_ok=True)
    ARTIFACT_DETECTION_FILE.write_text(
        render(build_artifact_detection_vectors()), encoding="utf-8", newline="\n"
    )
    print(f"Wrote {ARTIFACT_DETECTION_FILE}")


if __name__ == "__main__":
    main()
