import pytest

from overnight_hrv.validation.thresholds import (
    FlagCounts,
    best_threshold,
    count_flags,
    leave_one_out_flags,
    leave_one_out_thresholds,
)


def test_count_flags() -> None:
    counts = count_flags([True, True, False, False], [True, False, True, False])

    assert counts == FlagCounts(bad_flagged=1, bad_total=2, good_flagged=1, good_total=2)


def test_best_threshold_separates_when_it_can() -> None:
    assert best_threshold([1.0, 1.1, 1.6, 1.8], [False, False, True, True]) == pytest.approx(1.35)


def test_best_threshold_flags_nothing_when_flagging_never_helps() -> None:
    # The only bad value is the lowest: any threshold that catches it flags all good ones too.
    assert best_threshold([1.0, 1.5, 2.0], [True, False, False]) > 2.0


def test_ties_go_to_fewer_good_values_flagged() -> None:
    # Threshold 1.1 flags 2 bad and 1 good (score 1); 1.5 flags 1 bad and no good (score 1).
    values = [1.0, 1.2, 1.3, 1.7]
    bad = [False, True, False, True]

    assert best_threshold(values, bad) == pytest.approx(1.5)


def test_leave_one_out_does_not_let_a_value_choose_its_own_threshold() -> None:
    # Tuned on all five values, the threshold 1.5 would flag no good value. Without 1.25, the
    # threshold sits between 1.3 and 1.7, so 1.25 is missed; without 1.3, it drops to 1.125, so
    # the good value 1.3 is flagged.
    values = [1.0, 1.25, 1.3, 1.7, 1.8]
    bad = [False, True, False, True, True]

    assert leave_one_out_flags(values, bad) == [False, False, True, True, True]
    assert leave_one_out_thresholds(values, bad)[2] == pytest.approx(1.125)


def test_mismatched_lengths_are_rejected() -> None:
    with pytest.raises(ValueError):
        count_flags([True], [True, False])
    with pytest.raises(ValueError):
        best_threshold([], [])
