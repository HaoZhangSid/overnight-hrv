import pytest

from overnight_hrv.validation.metrics import (
    ConfusionCounts,
    Spread,
    confusion_counts,
    relative_error,
    rmssd_over_usable_pairs,
    spread,
)


def test_confusion_counts_item_by_item() -> None:
    flagged = [True, True, False, False, True, False]
    reference = [True, False, True, False, True, False]

    counts = confusion_counts(flagged, reference)

    assert counts == ConfusionCounts(
        true_positive=2, false_positive=1, false_negative=1, true_negative=2
    )
    assert counts.sensitivity == pytest.approx(2 / 3)
    assert counts.specificity == pytest.approx(2 / 3)
    assert counts.positive_predictive_value == pytest.approx(2 / 3)


def test_ratios_are_none_without_a_denominator() -> None:
    counts = confusion_counts([False, False], [False, False])

    assert counts.sensitivity is None
    assert counts.positive_predictive_value is None
    assert counts.specificity == 1.0


def test_confusion_counts_rejects_different_lengths() -> None:
    with pytest.raises(ValueError, match="Shapes differ"):
        confusion_counts([True], [True, False])


def test_counts_add_up_for_pooling() -> None:
    total = ConfusionCounts(1, 2, 3, 4) + ConfusionCounts(10, 20, 30, 40)

    assert total == ConfusionCounts(11, 22, 33, 44)


def test_rmssd_skips_pairs_that_touch_an_unusable_interval() -> None:
    # Same example as the RMSSD spec: only the pairs around 1600 are skipped.
    rr = [800, 850, 800, 1600, 850, 800, 850]
    usable = [True, True, True, False, True, True, True]

    assert rmssd_over_usable_pairs(rr, usable) == 50.0


def test_rmssd_without_usable_pairs_is_none() -> None:
    assert rmssd_over_usable_pairs([800, 900, 800], [True, False, True]) is None


def test_relative_error() -> None:
    assert relative_error(55.0, 50.0) == pytest.approx(0.1)
    assert relative_error(None, 50.0) is None
    assert relative_error(50.0, None) is None


def test_spread_skips_missing_values() -> None:
    result = spread([4.0, None, 1.0, 3.0, 2.0, 5.0])

    assert result == Spread(count=5, median=3.0, lower_quartile=2.0, upper_quartile=4.0)


def test_spread_of_nothing() -> None:
    result = spread([None])

    assert result.count == 0
    assert result.median is None
