import math

import numpy as np
import pytest

from overnight_hrv.artifacts import BeatStatus, detect_artifacts
from overnight_hrv.rmssd import RmssdParams, RmssdStatus, calculate_rmssd
from overnight_hrv.synthetic import clean_night, with_missed_beat

N = BeatStatus.NORMAL
DEV = BeatStatus.DEVIATES_FROM_LOCAL_MEDIAN
SMALL = RmssdParams(min_valid_pairs=3)


def alternating(beat_count: int, low: float = 800.0, high: float = 850.0) -> np.ndarray:
    """800, 850, 800, ...: every successive difference is ±50 ms, so RMSSD is exactly 50 ms."""
    return np.where(np.arange(beat_count) % 2 == 0, low, high)


def test_worked_example_from_the_spec() -> None:
    rr = [800, 850, 800, 1600, 850, 800, 850]

    result = calculate_rmssd(rr, detect_artifacts(rr), SMALL)

    assert result.status is RmssdStatus.OK
    assert result.rmssd_millis == 50.0
    assert result.valid_pair_count == 4
    assert result.normal_count == 6
    assert result.interval_count == 7
    assert result.normal_ratio == pytest.approx(6 / 7)


def test_known_rmssd_of_a_long_alternating_series() -> None:
    rr = alternating(1000)

    result = calculate_rmssd(rr, detect_artifacts(rr))

    assert result.rmssd_millis == 50.0
    assert result.valid_pair_count == 999


def test_pairs_touching_an_artifact_are_skipped_so_the_true_value_survives() -> None:
    recording = with_missed_beat(alternating(1000), 500)

    result = calculate_rmssd(recording.rr_millis, detect_artifacts(recording.rr_millis))

    assert result.rmssd_millis == 50.0
    assert result.valid_pair_count == 998 - 2


def test_matches_the_textbook_formula_on_a_clean_night() -> None:
    rr = clean_night(20_000, seed=7)

    result = calculate_rmssd(rr, [N] * len(rr))

    assert result.rmssd_millis == pytest.approx(math.sqrt(np.mean(np.diff(rr) ** 2)))


def test_empty_input_has_too_few_pairs_and_zero_ratio() -> None:
    result = calculate_rmssd([], [])

    assert result.status is RmssdStatus.TOO_FEW_VALID_PAIRS
    assert result.rmssd_millis is None
    assert result.normal_ratio == 0.0


def test_too_few_valid_pairs_is_checked_before_the_artifact_ratio() -> None:
    result = calculate_rmssd([800, 2500], [N, BeatStatus.OUT_OF_RANGE], SMALL)

    assert result.status is RmssdStatus.TOO_FEW_VALID_PAIRS


def test_too_many_artifacts_withholds_the_value() -> None:
    # 10 intervals, 3 artifacts in a row: ratio 0.7 < 0.8, yet 6 valid pairs remain.
    statuses = [N, N, N, DEV, DEV, DEV, N, N, N, N]

    result = calculate_rmssd(alternating(10), statuses, SMALL)

    assert result.status is RmssdStatus.TOO_MANY_ARTIFACTS
    assert result.valid_pair_count == 5
    assert result.rmssd_millis is None


def test_limits_are_inclusive() -> None:
    # 5 intervals, 1 artifact at the end: exactly 3 valid pairs and a ratio of exactly 0.8.
    params = RmssdParams(min_valid_pairs=3, min_normal_ratio=0.8)

    result = calculate_rmssd(alternating(5), [N, N, N, N, DEV], params)

    assert result.valid_pair_count == 3
    assert result.normal_ratio == 0.8
    assert result.status is RmssdStatus.OK


def test_rejects_status_count_that_does_not_match_the_intervals() -> None:
    with pytest.raises(ValueError, match="one per interval"):
        calculate_rmssd([800, 850], [N])


@pytest.mark.parametrize(
    "kwargs",
    [{"min_valid_pairs": 0}, {"min_normal_ratio": -0.1}, {"min_normal_ratio": 1.1}],
)
def test_rejects_invalid_parameters(kwargs: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        RmssdParams(**kwargs)
