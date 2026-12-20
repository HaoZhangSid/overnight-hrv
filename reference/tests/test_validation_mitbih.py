import csv
import math
from pathlib import Path

import numpy as np
import pytest

from overnight_hrv.validation.mitbih import (
    Group,
    RecordAnnotations,
    build_summary,
    evaluate_record,
    group_of,
    main,
    write_results_csv,
)

# At 1000 Hz one sample is one millisecond. Beat 6 is a premature ventricular beat (V): a short
# interval before it, a long compensatory interval after it.
RR = [800, 850, 800, 850, 800, 480, 1170, 850, 800, 850, 800]
SYMBOLS = ["N"] * 6 + ["V"] + ["N"] * 5


def record_with_one_pvc(
    record: str = "999", aux_notes: list[str] | None = None
) -> RecordAnnotations:
    beat_samples = np.concatenate([[0], np.cumsum(RR)]).tolist()
    # A rhythm annotation and a noise annotation in between, which are not beats.
    samples = [0, *beat_samples[:3], beat_samples[2] + 1, *beat_samples[3:]]
    symbols = ["+", *SYMBOLS[:3], "~", *SYMBOLS[3:]]
    notes = aux_notes if aux_notes is not None else ["(N"] + [""] * (len(samples) - 1)
    return RecordAnnotations(record, 1000.0, samples, symbols, notes)


def test_both_intervals_around_a_pvc_are_detected() -> None:
    result = evaluate_record(record_with_one_pvc())

    assert result.beat_count == 12
    assert result.interval_count == 11
    assert result.clean_nn_count == 9
    assert (result.true_positive, result.false_positive) == (2, 0)
    assert (result.false_negative, result.true_negative) == (0, 9)
    assert result.deviates_count == 2


def test_rmssd_columns() -> None:
    result = evaluate_record(record_with_one_pvc())

    assert result.rmssd_true_millis == 50.0
    assert result.rmssd_detector_ungated_millis == 50.0
    expected_raw = math.sqrt((7 * 50**2 + 2 * 320**2 + 690**2) / 10)
    assert result.rmssd_raw_millis == pytest.approx(expected_raw)
    # Far fewer than 250 pairs: the gated value is withheld, and that is reported, not an error.
    assert result.rmssd_detector_status == "TOO_FEW_VALID_PAIRS"
    assert result.rmssd_detector_millis is None
    assert result.relative_error_detector is None
    assert result.relative_error_detector_ungated == 0.0


def test_strict_reference_drops_an_interval_with_a_non_conducted_p_wave() -> None:
    annotations = record_with_one_pvc()
    # A non-conducted P wave ("x") inside the last interval: a pause, not a sinus NN interval.
    with_x = RecordAnnotations(
        annotations.record,
        annotations.sampling_hz,
        [*annotations.samples[:-1], annotations.samples[-1] - 400, annotations.samples[-1]],
        [*annotations.symbols[:-1], "x", annotations.symbols[-1]],
        [*annotations.aux_notes, ""],
    )

    result = evaluate_record(with_x)

    assert result.clean_nn_count == 9
    assert result.strict_clean_count == 8
    assert result.rmssd_true_strict_millis == 50.0
    # The noise marker ("~") between beats 2 and 3 only matters for the noise sensitivity analysis.
    assert result.rmssd_true_strict_no_noise_millis == 50.0


def test_detection_is_broken_down_by_ectopic_class() -> None:
    result = evaluate_record(record_with_one_pvc())

    assert result.by_ectopic_class["V"].true_positive == 2
    assert result.by_ectopic_class["S"].true_positive == 0


@pytest.mark.parametrize(
    ("record", "notes", "expected"),
    [
        ("100", ["(N", "", "(SVTA"], Group.MAIN),
        ("201", ["(N", "(AFIB\x00", ""], Group.ATRIAL_FIBRILLATION),
        ("217", ["(AFIB", "(P"], Group.EXCLUDED_PACED),
        ("102", ["(P"], Group.EXCLUDED_PACED),
    ],
)
def test_groups(record: str, notes: list[str], expected: Group) -> None:
    annotations = RecordAnnotations(record, 360.0, [0] * len(notes), ["+"] * len(notes), notes)

    assert group_of(annotations) is expected


def test_summary_pools_only_its_own_group() -> None:
    main_record = evaluate_record(record_with_one_pvc("100"))
    af_record = evaluate_record(record_with_one_pvc("201", ["(AFIB"] + [""] * 13))

    summary = build_summary([main_record, af_record])

    groups = summary["groups"]
    assert groups["main"]["records"] == ["100"]
    assert groups["atrial_fibrillation"]["records"] == ["201"]
    assert groups["main"]["pooled_detection"]["true_positive"] == 2
    assert set(summary["excluded_records"]) == {"102", "104", "107", "217"}


def test_csv_has_one_row_per_record_and_blank_for_missing_values(tmp_path: Path) -> None:
    path = tmp_path / "results.csv"

    write_results_csv([evaluate_record(record_with_one_pvc())], path)

    with path.open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 1
    assert rows[0]["record"] == "999"
    assert rows[0]["rmssd_detector_millis"] == ""
    assert "by_ectopic_class" not in rows[0]


def test_cli_requires_a_data_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("MITDB_DIR", raising=False)

    with pytest.raises(SystemExit):
        main(["--out", str(tmp_path)])


def test_quality_signals_are_computed_on_the_ungated_rmssd() -> None:
    result = evaluate_record(record_with_one_pvc())

    # Raw differences: +-50 seven times, -320, +690, -320. Median -50, MAD 100. Median RR 800.
    assert result.quality_agreement == pytest.approx(50 / (1.4826 * 100))
    assert result.quality_irregularity == pytest.approx(1.4826 * 100 / 800)
    # The kept differences are only +50 and -50, more of them -50: MAD 0, so undefined.
    assert result.quality_tail_weight is None


def test_summary_counts_flags_by_quality_signal() -> None:
    summary = build_summary([evaluate_record(record_with_one_pvc("100"))])

    signals = summary["groups"]["main"]["quality_signals"]
    assert set(signals) == {"quality_agreement", "quality_tail_weight", "quality_irregularity"}
    # The only record is withheld (too few pairs), so no returned value is judged.
    agreement = signals["quality_agreement"]
    assert agreement["returned"]["primary"]["pre_registered"]["bad_total"] == 0
    assert agreement["withheld_count"] == 1
    assert summary["groups"]["main"]["agreement_at_suggested_limit"]["flagged"] == []
