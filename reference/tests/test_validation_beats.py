import numpy as np
import pytest

from overnight_hrv.validation.beats import (
    AAMI_CLASSES,
    BEAT_SYMBOLS,
    aami_class,
    clean_nn_mask,
    ectopic_classes_per_interval,
    hrv_clean_mask,
    rr_intervals_millis,
    select_beats,
    spans_annotation,
)


def test_non_beat_annotations_are_dropped_and_order_is_kept() -> None:
    # "+" rhythm change, "~" noise, "|" isolated artifact, "x" non-conducted P wave.
    samples = [10, 20, 300, 310, 600, 700, 900]
    symbols = ["+", "N", "~", "V", "|", "x", "A"]

    beats = select_beats(samples, symbols)

    assert beats.symbols == ("N", "V", "A")
    assert beats.samples.tolist() == [20, 310, 900]


def test_select_beats_rejects_mismatched_lengths() -> None:
    with pytest.raises(ValueError, match="2 samples but 1 symbols"):
        select_beats([1, 2], ["N"])


@pytest.mark.parametrize(
    ("symbols", "expected"),
    [("NLRej", "N"), ("AaJSn", "S"), ("VEr", "V"), ("F", "F"), ("/fQ?B", "Q")],
)
def test_aami_classes(symbols: str, expected: str) -> None:
    assert {aami_class(symbol) for symbol in symbols} == {expected}


def test_every_beat_symbol_has_exactly_one_class() -> None:
    for symbol in BEAT_SYMBOLS:
        assert sum(symbol in members for members in AAMI_CLASSES.values()) == 1, symbol


def test_aami_class_rejects_non_beat_symbols() -> None:
    with pytest.raises(ValueError, match="Not a beat symbol"):
        aami_class("+")


def test_rr_intervals_at_360_hz() -> None:
    rr = rr_intervals_millis(np.array([0, 360, 648, 1008]), 360.0)

    assert rr.tolist() == pytest.approx([1000.0, 800.0, 1000.0])


def test_an_interval_is_clean_only_when_both_beats_are_n_class() -> None:
    #          N-N   N-V    V-N    N-L   L-A    A-e
    symbols = ["N", "N", "V", "N", "L", "A", "e"]

    assert clean_nn_mask(symbols).tolist() == [True, False, False, True, False, False]


def test_a_single_beat_has_no_intervals() -> None:
    assert clean_nn_mask(["N"]).tolist() == []


def test_ectopic_classes_name_the_non_normal_bounding_beats() -> None:
    assert ectopic_classes_per_interval(["N", "N", "A", "V", "N"]) == [
        frozenset(),
        frozenset({"S"}),
        frozenset({"S", "V"}),
        frozenset({"V"}),
    ]


def test_an_annotation_spans_an_interval_only_strictly_inside_it() -> None:
    beat_samples = np.array([100, 200, 300, 400])

    # 150 is inside interval 0; 300 is a beat time, not inside any interval; 50 and 450 are outside.
    spans = spans_annotation(beat_samples, [150, 300, 50, 450])

    assert spans.tolist() == [True, False, False]


def test_strict_reference_drops_gap_spanning_and_too_long_intervals() -> None:
    clean = np.array([True, True, True, False, True])
    rr = np.array([800.0, 800.0, 2500.0, 800.0, 2000.0])
    spans_gap = np.array([False, True, False, False, False])

    strict = hrv_clean_mask(clean, rr, spans_gap)

    # Interval 1 spans a gap, 2 is too long, 3 was not clean; exactly 2000 ms is still allowed.
    assert strict.tolist() == [True, False, False, False, True]
