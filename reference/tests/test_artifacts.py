import math

import pytest

from overnight_hrv.artifacts import ArtifactDetectionParams, BeatStatus, detect_artifacts
from overnight_hrv.synthetic import (
    SyntheticRecording,
    clean_night,
    with_extra_beat,
    with_missed_beat,
    with_spike,
)

N = BeatStatus.NORMAL
OUT = BeatStatus.OUT_OF_RANGE
DEV = BeatStatus.DEVIATES_FROM_LOCAL_MEDIAN


def artifact_indices(statuses: list[BeatStatus]) -> set[int]:
    return {i for i, status in enumerate(statuses) if status.is_artifact}


def test_worked_example_from_the_spec() -> None:
    rr = [800, 810, 1600, 790, 805, 2500, 820]

    assert detect_artifacts(rr) == [N, N, DEV, N, N, OUT, N]


def test_empty_input_gives_no_statuses() -> None:
    assert detect_artifacts([]) == []


def test_single_interval_has_no_context_so_only_the_range_check_applies() -> None:
    assert detect_artifacts([800]) == [N]
    assert detect_artifacts([250]) == [OUT]


def test_range_bounds_are_inclusive() -> None:
    assert detect_artifacts([300, 300, 300]) == [N, N, N]
    assert detect_artifacts([2000, 2000, 2000]) == [N, N, N]


def test_deviation_of_exactly_the_threshold_is_normal() -> None:
    # Neighbour median is 1000, so the limit is 200: 1200 is on the line, 1201 is over it.
    assert detect_artifacts([1000, 1200, 1000]) == [N, N, N]
    assert detect_artifacts([1000, 1201, 1000]) == [N, DEV, N]


def test_out_of_range_neighbours_are_ignored_by_the_local_median() -> None:
    # Without ignoring 250, the median for the middle 900 would be pulled down.
    assert detect_artifacts([250, 900, 250]) == [OUT, N, OUT]


def test_clean_night_has_no_artifacts() -> None:
    rr = clean_night(30_000, seed=1)

    assert artifact_indices(detect_artifacts(rr)) == set()


@pytest.mark.parametrize(
    "recording",
    [
        with_missed_beat(clean_night(500, seed=2), 200),
        with_extra_beat(clean_night(500, seed=3), 200),
        with_spike(clean_night(500, seed=4), 200, 2500.0),
        with_spike(clean_night(500, seed=5), 200, 250.0),
    ],
    ids=["missed beat", "extra beat", "long spike", "short spike"],
)
def test_finds_exactly_the_injected_artifacts(recording: SyntheticRecording) -> None:
    statuses = detect_artifacts(recording.rr_millis)

    assert artifact_indices(statuses) == recording.artifact_indices


def test_custom_parameters_change_the_result() -> None:
    strict = ArtifactDetectionParams(relative_threshold=0.05)

    assert detect_artifacts([1000, 1100, 1000], strict) == [N, DEV, N]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"min_plausible_millis": 0},
        {"min_plausible_millis": 2000, "max_plausible_millis": 300},
        {"max_plausible_millis": math.inf},
        {"relative_threshold": 0},
        {"relative_threshold": math.inf},
        {"window_radius": 0},
    ],
)
def test_rejects_invalid_parameters(kwargs: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        ArtifactDetectionParams(**kwargs)
