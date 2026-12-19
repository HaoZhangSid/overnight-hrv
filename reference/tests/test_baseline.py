import math
from datetime import date, timedelta

import pytest

from overnight_hrv.baseline import (
    BaselineParams,
    BaselineStatus,
    NightlyRmssd,
    assess_baseline,
)
from overnight_hrv.synthetic import nightly_rmssd_series

START = date(2026, 3, 1)


def nights(*rmssd: float | None, start: date = START) -> list[NightlyRmssd]:
    return [NightlyRmssd(start + timedelta(days=i), value) for i, value in enumerate(rmssd)]


def statuses(*rmssd: float | None, params: BaselineParams | None = None) -> list[BaselineStatus]:
    return [a.status for a in assess_baseline(nights(*rmssd), params)]


FOUR = BaselineParams(min_baseline_nights=4)


def test_worked_example_from_the_spec() -> None:
    tonight = assess_baseline(nights(50, 40, 45, 60, 48), FOUR)[-1]

    assert tonight.status is BaselineStatus.WITHIN_NORMAL
    assert tonight.baseline_night_count == 4
    assert tonight.typical_millis == pytest.approx(48.2057, abs=1e-4)
    assert tonight.lower_millis == pytest.approx(40.5866, abs=1e-4)
    assert tonight.upper_millis == pytest.approx(57.2551, abs=1e-4)
    assert tonight.relative_deviation == pytest.approx(-0.00427, abs=1e-5)


def test_low_night_is_below_normal() -> None:
    tonight = assess_baseline(nights(50, 40, 45, 60, 35), FOUR)[-1]

    assert tonight.status is BaselineStatus.BELOW_NORMAL
    assert tonight.relative_deviation == pytest.approx(-0.274, abs=1e-3)


def test_high_night_is_above_normal() -> None:
    assert statuses(50, 40, 45, 60, 70, params=FOUR)[-1] is BaselineStatus.ABOVE_NORMAL


def test_baseline_is_learning_until_enough_nights_are_measured() -> None:
    result = assess_baseline(nights(50, 40, 45, 60, 48), FOUR)

    assert [a.status for a in result[:4]] == [BaselineStatus.BASELINE_LEARNING] * 4
    assert [a.baseline_night_count for a in result] == [0, 1, 2, 3, 4]
    assert all(a.typical_millis is None for a in result[:4])


def test_missing_night_reports_no_measurement_but_keeps_the_baseline() -> None:
    tonight = assess_baseline(nights(50, 40, 45, 60, None), FOUR)[-1]

    assert tonight.status is BaselineStatus.NO_MEASUREMENT
    assert tonight.typical_millis is not None
    assert tonight.relative_deviation is None


def test_missing_nights_do_not_count_towards_the_baseline() -> None:
    result = assess_baseline(nights(50, None, 40, None, 45, 60, 48), FOUR)

    assert result[-1].baseline_night_count == 4
    assert result[-2].status is BaselineStatus.BASELINE_LEARNING


def test_tonight_is_never_part_of_its_own_baseline() -> None:
    # A huge outlier tonight must not widen the range that judges it.
    tonight = assess_baseline(nights(50, 40, 45, 60, 500), FOUR)[-1]

    assert tonight.baseline_night_count == 4
    assert tonight.status is BaselineStatus.ABOVE_NORMAL


def test_nights_older_than_the_window_are_dropped() -> None:
    params = BaselineParams(window_days=7, min_baseline_nights=4)
    old = nights(50, 40, 45, 60)
    recent = [NightlyRmssd(START + timedelta(days=30), 48)]

    tonight = assess_baseline(old + recent, params)[-1]

    assert tonight.baseline_night_count == 0
    assert tonight.status is BaselineStatus.BASELINE_LEARNING


def test_window_includes_exactly_window_days_back() -> None:
    params = BaselineParams(window_days=4, min_baseline_nights=4)

    # Nights 1-4 March are within [5 March - 4 days, 4 March].
    assert assess_baseline(nights(50, 40, 45, 60, 48), params)[-1].baseline_night_count == 4
    # Night 1 March is outside the window for 6 March.
    assert assess_baseline(nights(50, 40, 45, 60, 48, 47), params)[-1].baseline_night_count == 4


def test_finds_a_sustained_drop_in_synthetic_data() -> None:
    history = list(nightly_rmssd_series(40, typical_millis=45.0, log_sd=0.05, seed=3))
    dropped = [value * 0.7 for value in history[-5:]]  # 30 % lower for the last 5 nights

    result = assess_baseline(nights(*history[:-5], *dropped))

    assert [a.status for a in result[-5:]] == [BaselineStatus.BELOW_NORMAL] * 5
    assert result[-6].typical_millis == pytest.approx(45.0, rel=0.05)


def test_stable_synthetic_history_is_mostly_within_normal() -> None:
    result = assess_baseline(nights(*nightly_rmssd_series(200, seed=4)))
    assessed = [a for a in result if a.status is not BaselineStatus.BASELINE_LEARNING]
    share_within = sum(a.status is BaselineStatus.WITHIN_NORMAL for a in assessed) / len(assessed)

    # With a range of +/- 1 SD, about 68 % of ordinary nights should fall inside.
    assert 0.55 < share_within < 0.80


def test_rejects_dates_out_of_order() -> None:
    swapped = [NightlyRmssd(date(2026, 3, 2), 50), NightlyRmssd(date(2026, 3, 1), 50)]

    with pytest.raises(ValueError, match="strictly increasing"):
        assess_baseline(swapped)


def test_rejects_duplicate_dates() -> None:
    duplicate = [NightlyRmssd(START, 50), NightlyRmssd(START, 45)]

    with pytest.raises(ValueError, match="strictly increasing"):
        assess_baseline(duplicate)


@pytest.mark.parametrize("value", [0.0, -1.0, math.nan, math.inf])
def test_rejects_invalid_rmssd(value: float) -> None:
    with pytest.raises(ValueError):
        NightlyRmssd(START, value)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"window_days": 0},
        {"min_baseline_nights": 1},
        {"window_days": 5, "min_baseline_nights": 6},
        {"normal_range_width_sd": 0},
        {"normal_range_width_sd": math.inf},
    ],
)
def test_rejects_invalid_parameters(kwargs: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        BaselineParams(**kwargs)
