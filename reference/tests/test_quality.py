import numpy as np
import pytest

from overnight_hrv.artifacts import BeatStatus, detect_artifacts
from overnight_hrv.quality import agreement_ratio, irregularity, robust_scale, tail_weight
from overnight_hrv.rmssd import RmssdParams, calculate_rmssd

N = BeatStatus.NORMAL
UNGATED = RmssdParams(min_valid_pairs=1, min_normal_ratio=0.0)


def test_robust_scale_ignores_a_single_outlier() -> None:
    # Median 0, absolute deviations [0, 0, 10, 10, 1000]: MAD is 10.
    assert robust_scale([0, 10, -10, 0, 1000]) == pytest.approx(14.826)


def test_robust_scale_of_nothing_is_undefined() -> None:
    assert robust_scale([]) is None


def sinus(cycles: int) -> list[float]:
    """Differences +50, -50, 0, +25, -25, repeated: median difference 0, MAD 25, median RR 800."""
    rr = [800.0]
    for _ in range(cycles):
        for difference in (50, -50, 0, 25, -25):
            rr.append(rr[-1] + difference)
    return rr


def test_agreement_compares_rmssd_with_the_robust_scale_of_raw_differences() -> None:
    rr = sinus(4)

    assert agreement_ratio(35.0, rr) == pytest.approx(35.0 / (1.4826 * 25))


def test_a_missed_ectopic_beat_raises_the_agreement_ratio() -> None:
    # A premature beat that stays within the detector's 20 % threshold: 800 -> 680 -> 920.
    clean = sinus(20)
    with_ectopic = [*clean, 680.0, 920.0, *sinus(20)]

    def agreement(rr: list[float]) -> float | None:
        statuses = detect_artifacts(rr)
        assert all(status is N for status in statuses)
        rmssd = calculate_rmssd(rr, statuses, UNGATED).rmssd_millis
        assert rmssd is not None
        return agreement_ratio(rmssd, rr)

    clean_ratio, ectopic_ratio = agreement(clean), agreement(with_ectopic)

    assert clean_ratio is not None and ectopic_ratio is not None
    assert ectopic_ratio > 1.1 * clean_ratio  # one beat in 200 already shows


def test_tail_weight_uses_only_pairs_of_normal_intervals() -> None:
    rr = [800, 850, 800, 1600, 850, 800, 850]
    statuses = [N, N, N, BeatStatus.OUT_OF_RANGE, N, N, N]

    # Kept differences: +50, -50, -50, +50; median 0, MAD 50; RMSSD 50.
    assert tail_weight(50.0, rr, statuses) == pytest.approx(1 / 1.4826)


def test_irregularity_is_relative_to_the_median_interval() -> None:
    assert irregularity(sinus(4)) == pytest.approx(1.4826 * 25 / 800)


def test_signals_are_undefined_when_the_scale_is_zero() -> None:
    constant = [800.0] * 10

    assert agreement_ratio(10.0, constant) is None
    assert tail_weight(10.0, constant, [N] * 10) is None
    assert irregularity(constant) == 0.0
    assert irregularity([800.0]) is None


def test_tail_weight_needs_one_status_per_interval() -> None:
    with pytest.raises(ValueError):
        tail_weight(50.0, [800, 850, 800], [N, N])


def agreement_of_clean_differences(differences: np.ndarray) -> float | None:
    # No artifacts: every difference counts, so the RMSSD is the root mean square of all of them.
    rr = 5000.0 + np.concatenate([[0.0], np.cumsum(differences)])
    return agreement_ratio(float(np.sqrt(np.mean(differences**2))), rr)


@pytest.mark.parametrize(
    ("label", "expected"),
    [("normal", 1.00), ("halves_sd_ratio_2", 1.16), ("halves_sd_ratio_3", 1.40), ("laplace", 1.38)],
)
def test_clean_but_heavy_tailed_differences_raise_the_agreement_ratio(
    label: str, expected: float
) -> None:
    """Documents a limitation: without any artifact, A is above 1 when the differences are not
    normal, for example when a night mixes calm and restless stretches."""
    rng = np.random.default_rng(1)
    n = 20_000
    differences = {
        "normal": lambda: rng.normal(0, 1, 2 * n),
        "halves_sd_ratio_2": lambda: np.concatenate([rng.normal(0, 1, n), rng.normal(0, 2, n)]),
        "halves_sd_ratio_3": lambda: np.concatenate([rng.normal(0, 1, n), rng.normal(0, 3, n)]),
        "laplace": lambda: rng.laplace(0, 1, 2 * n),
    }[label]()

    assert agreement_of_clean_differences(differences) == pytest.approx(expected, abs=0.04)
