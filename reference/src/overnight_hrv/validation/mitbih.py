"""Validate artifact detection and RMSSD against the MIT-BIH Arrhythmia Database.

Reference labels come from the cardiologists' beat annotations: an RR interval is a clean NN
interval when both of its beats are in the AAMI N class (the primary reference). A strict
reference also drops clean NN intervals that span a gap annotation or exceed 2000 ms. The detector
sees only the RR intervals.
Method and results: docs/validation/mit-bih.md.

Usage::

    python -m overnight_hrv.validation.mitbih --data-dir <mitdb folder> --out <output folder>

The data folder must hold the ``RECORDS`` file and the ``.atr`` and ``.hea`` file of each record.
"""

import argparse
import csv
import json
import os
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass, field, fields
from enum import StrEnum
from pathlib import Path

import numpy as np

from overnight_hrv.artifacts import ArtifactDetectionParams, BeatStatus, detect_artifacts
from overnight_hrv.quality import agreement_ratio, irregularity, tail_weight
from overnight_hrv.rmssd import RmssdParams, RmssdStatus, calculate_rmssd
from overnight_hrv.validation.beats import (
    AAMI_CLASSES,
    GAP_SYMBOLS,
    NOISE_SYMBOL,
    clean_nn_mask,
    ectopic_classes_per_interval,
    hrv_clean_mask,
    rr_intervals_millis,
    select_beats,
    spans_annotation,
)
from overnight_hrv.validation.metrics import (
    ConfusionCounts,
    confusion_counts,
    relative_error,
    rmssd_over_usable_pairs,
    spread,
)
from overnight_hrv.validation.thresholds import count_flags, leave_one_out_thresholds

DATA_DIR_ENV = "MITDB_DIR"
PACED_RECORDS = frozenset({"102", "104", "107", "217"})
ATRIAL_FIBRILLATION_RHYTHM = "(AFIB"
UNGATED = RmssdParams(min_valid_pairs=1, min_normal_ratio=0.0)
LARGE_ERROR = 0.25
"""A returned RMSSD more than 25 % off the reference is counted as a large error."""
MIN_POSITIVES_FOR_SENSITIVITY = 10
"""Per-record sensitivity from fewer reference positives than this is too noisy to report."""
QUALITY_SIGNALS = ("quality_agreement", "quality_tail_weight", "quality_irregularity")
PRE_REGISTERED_LIMITS: dict[str, tuple[float | None, float]] = {
    "quality_agreement": (0.5, 2.0),
    "quality_tail_weight": (None, 2.0),
    "quality_irregularity": (None, 0.10),
}
"""Per candidate quality signal, (lower, upper): a value below lower or above upper is flagged.
Fixed before the signals were computed on MIT-BIH; see docs/spec/proposals/quality-signal.md."""
SUGGESTED_AGREEMENT_MAX = 1.25
"""Upper limit for the agreement ratio suggested by the leave-one-record-out thresholds. Found on
this same data, not pre-registered: reported to show its effect, not as a validated value."""


class Group(StrEnum):
    """Which part of the analysis a record belongs to."""

    MAIN = "main"
    ATRIAL_FIBRILLATION = "atrial_fibrillation"
    EXCLUDED_PACED = "excluded_paced"


@dataclass(frozen=True)
class RecordAnnotations:
    """The reference annotations of one record, as read from its ``.atr`` file."""

    record: str
    sampling_hz: float
    samples: Sequence[int]
    symbols: Sequence[str]
    aux_notes: Sequence[str]


@dataclass(frozen=True)
class RecordResult:
    """Everything measured on one record; one row of ``results.csv``."""

    record: str
    group: str
    beat_count: int
    interval_count: int
    clean_nn_count: int
    out_of_range_count: int
    deviates_count: int
    true_positive: int
    false_positive: int
    false_negative: int
    true_negative: int
    reference_positive_count: int
    sensitivity: float | None
    specificity: float | None
    positive_predictive_value: float | None
    rmssd_true_millis: float | None
    rmssd_raw_millis: float | None
    rmssd_detector_ungated_millis: float | None
    rmssd_detector_status: str
    rmssd_detector_millis: float | None
    detector_normal_ratio: float
    detector_valid_pair_count: int
    relative_error_raw: float | None
    relative_error_detector_ungated: float | None
    relative_error_detector: float | None
    strict_clean_count: int
    rmssd_true_strict_millis: float | None
    relative_error_detector_ungated_strict: float | None
    relative_error_detector_strict: float | None
    rmssd_true_strict_no_noise_millis: float | None
    relative_error_detector_ungated_strict_no_noise: float | None
    # Candidate quality signals (docs/spec/proposals/quality-signal.md), all computed on the
    # ungated RMSSD so that every record has them.
    quality_agreement: float | None
    quality_tail_weight: float | None
    quality_irregularity: float | None
    # Not written to the CSV: per AAMI class, how many intervals touching such a beat were flagged.
    by_ectopic_class: dict[str, ConfusionCounts] = field(default_factory=dict, compare=False)

    @property
    def confusion(self) -> ConfusionCounts:
        return ConfusionCounts(
            self.true_positive, self.false_positive, self.false_negative, self.true_negative
        )


def group_of(annotations: RecordAnnotations) -> Group:
    """Paced records are excluded; records with any atrial fibrillation are analysed apart."""
    if annotations.record in PACED_RECORDS:
        return Group.EXCLUDED_PACED
    rhythms = {note.rstrip("\x00") for note in annotations.aux_notes}
    if ATRIAL_FIBRILLATION_RHYTHM in rhythms:
        return Group.ATRIAL_FIBRILLATION
    return Group.MAIN


def evaluate_record(
    annotations: RecordAnnotations,
    detection_params: ArtifactDetectionParams | None = None,
    rmssd_params: RmssdParams | None = None,
) -> RecordResult:
    """Run the detector and RMSSD on one record and compare them with the reference labels."""
    beats = select_beats(annotations.samples, annotations.symbols)
    rr = rr_intervals_millis(beats.samples, annotations.sampling_hz)
    clean = clean_nn_mask(beats.symbols)

    statuses = detect_artifacts(rr, detection_params)
    flagged = np.array([status.is_artifact for status in statuses], dtype=bool)
    confusion = confusion_counts(flagged, ~clean)

    detector = calculate_rmssd(rr, statuses, rmssd_params)
    detector_ungated = calculate_rmssd(rr, statuses, UNGATED).rmssd_millis
    rmssd_true = rmssd_over_usable_pairs(rr, clean)
    rmssd_raw = rmssd_over_usable_pairs(rr, np.ones(len(rr), dtype=bool))

    spans_gap = _spans_symbols(annotations, beats.samples, GAP_SYMBOLS)
    strict = hrv_clean_mask(clean, rr, spans_gap)
    no_noise = strict & ~_spans_symbols(annotations, beats.samples, {NOISE_SYMBOL})
    rmssd_strict = rmssd_over_usable_pairs(rr, strict)
    rmssd_strict_no_noise = rmssd_over_usable_pairs(rr, no_noise)

    return RecordResult(
        record=annotations.record,
        group=group_of(annotations).value,
        beat_count=len(beats.symbols),
        interval_count=len(rr),
        clean_nn_count=int(clean.sum()),
        out_of_range_count=statuses.count(BeatStatus.OUT_OF_RANGE),
        deviates_count=statuses.count(BeatStatus.DEVIATES_FROM_LOCAL_MEDIAN),
        true_positive=confusion.true_positive,
        false_positive=confusion.false_positive,
        false_negative=confusion.false_negative,
        true_negative=confusion.true_negative,
        reference_positive_count=confusion.true_positive + confusion.false_negative,
        sensitivity=confusion.sensitivity,
        specificity=confusion.specificity,
        positive_predictive_value=confusion.positive_predictive_value,
        rmssd_true_millis=rmssd_true,
        rmssd_raw_millis=rmssd_raw,
        rmssd_detector_ungated_millis=detector_ungated,
        rmssd_detector_status=detector.status.value,
        rmssd_detector_millis=detector.rmssd_millis,
        detector_normal_ratio=detector.normal_ratio,
        detector_valid_pair_count=detector.valid_pair_count,
        relative_error_raw=relative_error(rmssd_raw, rmssd_true),
        relative_error_detector_ungated=relative_error(detector_ungated, rmssd_true),
        relative_error_detector=relative_error(detector.rmssd_millis, rmssd_true),
        strict_clean_count=int(strict.sum()),
        rmssd_true_strict_millis=rmssd_strict,
        relative_error_detector_ungated_strict=relative_error(detector_ungated, rmssd_strict),
        relative_error_detector_strict=relative_error(detector.rmssd_millis, rmssd_strict),
        rmssd_true_strict_no_noise_millis=rmssd_strict_no_noise,
        relative_error_detector_ungated_strict_no_noise=relative_error(
            detector_ungated, rmssd_strict_no_noise
        ),
        quality_agreement=_signal(agreement_ratio, detector_ungated, rr),
        quality_tail_weight=_signal(tail_weight, detector_ungated, rr, statuses),
        quality_irregularity=irregularity(rr),
        by_ectopic_class=_detection_by_ectopic_class(beats.symbols, flagged),
    )


def _signal(
    function: Callable[..., float | None], rmssd: float | None, *args: object
) -> float | None:
    return None if rmssd is None else function(rmssd, *args)


def _spans_symbols(
    annotations: RecordAnnotations, beat_samples: np.ndarray, symbols: Iterable[str]
) -> np.ndarray:
    """Per RR interval: whether an annotation with one of the symbols lies inside it."""
    wanted = set(symbols)
    marker_samples = [
        sample
        for sample, symbol in zip(annotations.samples, annotations.symbols, strict=True)
        if symbol in wanted
    ]
    return spans_annotation(beat_samples, marker_samples)


def _detection_by_ectopic_class(
    symbols: Sequence[str], flagged: np.ndarray
) -> dict[str, ConfusionCounts]:
    """Per AAMI class: flagged (true positive) and missed (false negative) intervals touching it.

    An interval between, say, an S beat and a V beat counts in both classes.
    """
    counts = {name: ConfusionCounts() for name in AAMI_CLASSES if name != "N"}
    for classes, is_flagged in zip(ectopic_classes_per_interval(symbols), flagged, strict=True):
        hit = ConfusionCounts(true_positive=1) if is_flagged else ConfusionCounts(false_negative=1)
        for name in classes:
            counts[name] += hit
    return counts


def summarize_group(results: Sequence[RecordResult]) -> dict[str, object]:
    """Pooled detection counts and the spread of RMSSD errors over the records of one group."""
    returned = [r for r in results if r.rmssd_detector_status == RmssdStatus.OK.value]
    return {
        "records": [r.record for r in results],
        "pooled_detection": _confusion_summary(
            sum((result.confusion for result in results), ConfusionCounts())
        ),
        "per_record_sensitivity_median": {
            "all_defined": spread([r.sensitivity for r in results]).median,
            f"at_least_{MIN_POSITIVES_FOR_SENSITIVITY}_positives": spread(
                [
                    r.sensitivity
                    for r in results
                    if r.reference_positive_count >= MIN_POSITIVES_FOR_SENSITIVITY
                ]
            ).median,
        },
        "sensitivity_by_ectopic_class": _sensitivity_by_class(results),
        "primary_reference": _rmssd_errors(
            results,
            raw=lambda r: r.relative_error_raw,
            ungated=lambda r: r.relative_error_detector_ungated,
            gated=lambda r: r.relative_error_detector,
        ),
        "strict_reference": _rmssd_errors(
            results,
            raw=lambda r: relative_error(r.rmssd_raw_millis, r.rmssd_true_strict_millis),
            ungated=lambda r: r.relative_error_detector_ungated_strict,
            gated=lambda r: r.relative_error_detector_strict,
        ),
        "strict_reference_without_noise_markers": {
            "detector_ungated": _abs_spread(
                r.relative_error_detector_ungated_strict_no_noise for r in results
            ),
        },
        "strict_reference_undefined": [
            r.record for r in results if r.rmssd_true_strict_millis is None
        ],
        "rmssd_withheld": {
            r.record: r.rmssd_detector_status
            for r in results
            if r.rmssd_detector_status != RmssdStatus.OK.value
        },
        "returned_count": len(returned),
        "quality_signals": _quality_signals(results),
        "agreement_at_suggested_limit": _agreement_at_suggested_limit(results),
    }


def flagged_by_pre_registered_rule(result: RecordResult, signal: str) -> bool:
    """Whether the candidate signal flags the record under the limits fixed in advance."""
    value = getattr(result, signal)
    if value is None:
        return False
    lower, upper = PRE_REGISTERED_LIMITS[signal]
    return value > upper or (lower is not None and value < lower)


def _agreement_at_suggested_limit(results: Sequence[RecordResult]) -> dict[str, object]:
    """Returned values before and after also withholding those with agreement above the limit."""
    returned = [r for r in results if r.rmssd_detector_status == RmssdStatus.OK.value]
    kept = [
        r
        for r in returned
        if r.quality_agreement is None or r.quality_agreement <= SUGGESTED_AGREEMENT_MAX
    ]
    summary: dict[str, object] = {
        "limit": SUGGESTED_AGREEMENT_MAX,
        "flagged": [r.record for r in returned if r not in kept],
    }
    for name, error in (
        ("primary", lambda r: r.relative_error_detector),
        ("strict", lambda r: r.relative_error_detector_strict),
    ):
        # A record without a reference error (undefined reference RMSSD) counts as good.
        bad = [(e := error(r)) is not None and abs(e) > LARGE_ERROR for r in returned]
        flagged = [r not in kept for r in returned]
        summary[name] = {
            **asdict(count_flags(flagged, bad)),
            "absolute_relative_error_before": _abs_spread(map(error, returned)),
            "absolute_relative_error_after": _abs_spread(map(error, kept)),
        }
    return summary


def _quality_signals(results: Sequence[RecordResult]) -> dict[str, object]:
    """How each candidate signal judges the values the gates return, and the withheld records.

    A returned value is bad when it is more than ``LARGE_ERROR`` off the reference. Besides the
    pre-registered limits, a leave-one-record-out threshold (rule: value above threshold) is
    tuned on the other returned records of the group, as a check for overfitting.
    """
    returned = [r for r in results if r.rmssd_detector_status == RmssdStatus.OK.value]
    withheld = [r for r in results if r.rmssd_detector_status != RmssdStatus.OK.value]
    summary: dict[str, object] = {}
    for signal in QUALITY_SIGNALS:
        judged = [r for r in returned if getattr(r, signal) is not None]
        values = [getattr(r, signal) for r in judged]
        per_reference: dict[str, object] = {}
        for name, error in (
            ("primary", lambda r: r.relative_error_detector),
            ("strict", lambda r: r.relative_error_detector_strict),
        ):
            # A record without a reference error (undefined reference RMSSD) counts as good.
            bad = [(e := error(r)) is not None and abs(e) > LARGE_ERROR for r in judged]
            pre = [flagged_by_pre_registered_rule(r, signal) for r in judged]
            thresholds = leave_one_out_thresholds(values, bad) if values else []
            loro = [v > t for v, t in zip(values, thresholds, strict=True)]
            per_reference[name] = {
                "bad_records": [r.record for r, b in zip(judged, bad, strict=True) if b],
                "pre_registered": {
                    **asdict(count_flags(pre, bad)),
                    "flagged": [r.record for r, f in zip(judged, pre, strict=True) if f],
                },
                "leave_one_record_out": {
                    **asdict(count_flags(loro, bad)),
                    "flagged": [r.record for r, f in zip(judged, loro, strict=True) if f],
                    "threshold_range": [min(thresholds), max(thresholds)] if thresholds else None,
                },
            }
        summary[signal] = {
            "pre_registered_limits": PRE_REGISTERED_LIMITS[signal],
            "returned": per_reference,
            "withheld_flagged_by_pre_registered_rule": [
                r.record for r in withheld if flagged_by_pre_registered_rule(r, signal)
            ],
            "withheld_count": len(withheld),
        }
    return summary


def _sensitivity_by_class(results: Sequence[RecordResult]) -> dict[str, object]:
    summary: dict[str, object] = {}
    for name in AAMI_CLASSES:
        if name == "N":
            continue
        counts = sum((r.by_ectopic_class[name] for r in results), ConfusionCounts())
        summary[name] = {
            "intervals": counts.true_positive + counts.false_negative,
            "sensitivity": counts.sensitivity,
        }
    return summary


ErrorOf = Callable[[RecordResult], float | None]


def _rmssd_errors(
    results: Sequence[RecordResult], raw: ErrorOf, ungated: ErrorOf, gated: ErrorOf
) -> dict[str, object]:
    """RMSSD errors against one reference.

    ``detector_ungated_on_returned`` uses the same records as ``detector_gated``, so the two
    differ only in which records are counted, never in the values: the gates only withhold.
    """
    returned = [r for r in results if r.rmssd_detector_status == RmssdStatus.OK.value]
    large = {
        r.record: {"relative_error": error, "normal_ratio": r.detector_normal_ratio}
        for r in returned
        if (error := gated(r)) is not None and abs(error) > LARGE_ERROR
    }
    return {
        "absolute_relative_error": {
            "raw": _abs_spread(map(raw, results)),
            "detector_ungated": _abs_spread(map(ungated, results)),
            "detector_ungated_on_returned": _abs_spread(map(ungated, returned)),
            "detector_gated": _abs_spread(map(gated, results)),
        },
        "signed_relative_error_median": {
            "raw": spread(list(map(raw, results))).median,
            "detector_ungated": spread(list(map(ungated, results))).median,
            "detector_gated": spread(list(map(gated, results))).median,
        },
        f"returned_values_more_than_{round(LARGE_ERROR * 100)}_percent_off": large,
    }


def _confusion_summary(counts: ConfusionCounts) -> dict[str, object]:
    return {
        **asdict(counts),
        "sensitivity": counts.sensitivity,
        "specificity": counts.specificity,
        "positive_predictive_value": counts.positive_predictive_value,
    }


def _abs_spread(values: Iterable[float | None]) -> dict[str, object]:
    return asdict(spread([abs(value) for value in values if value is not None]))


def build_summary(results: Sequence[RecordResult]) -> dict[str, object]:
    """The content of ``summary.json``."""
    return {
        "database": "MIT-BIH Arrhythmia Database v1.0.0 (PhysioNet), reference annotations .atr",
        "artifact_detection_params": asdict(ArtifactDetectionParams()),
        "rmssd_params": asdict(RmssdParams()),
        "excluded_records": {
            record: "paced rhythm: most beats are paced, so there are few NN intervals"
            for record in sorted(PACED_RECORDS)
        },
        "groups": {
            group.value: summarize_group([r for r in results if r.group == group.value])
            for group in (Group.MAIN, Group.ATRIAL_FIBRILLATION)
        },
    }


def read_record_names(data_dir: Path) -> list[str]:
    """The record names listed in the database's ``RECORDS`` file."""
    return (data_dir / "RECORDS").read_text(encoding="ascii").split()


def load_annotations(data_dir: Path, record: str) -> RecordAnnotations:
    """Read the reference annotations of one record. Needs the ``validation`` extra (wfdb)."""
    import wfdb  # Imported here so that the rest of this module works without wfdb.

    annotation = wfdb.read_annotations(str(data_dir / record), annotator="atr")
    return RecordAnnotations(
        record=record,
        sampling_hz=float(annotation.fs),
        samples=[int(sample) for sample in annotation.sample],
        symbols=list(annotation.symbol),
        aux_notes=list(annotation.aux_note),
    )


def write_results_csv(results: Sequence[RecordResult], path: Path) -> None:
    columns = [f.name for f in fields(RecordResult) if f.name != "by_ectopic_class"]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        for result in results:
            writer.writerow(["" if (v := getattr(result, c)) is None else v for c in columns])


def run(data_dir: Path, out_dir: Path) -> dict[str, object]:
    """Evaluate every non-paced record, write ``results.csv`` and ``summary.json``."""
    annotations = (load_annotations(data_dir, record) for record in read_record_names(data_dir))
    results = [evaluate_record(a) for a in annotations if group_of(a) is not Group.EXCLUDED_PACED]
    summary = build_summary(results)

    out_dir.mkdir(parents=True, exist_ok=True)
    write_results_csv(results, out_dir / "results.csv")
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=os.environ.get(DATA_DIR_ENV),
        help=f"Folder with the MIT-BIH RECORDS, .atr and .hea files (default: ${DATA_DIR_ENV})",
    )
    parser.add_argument("--out", type=Path, required=True, help="Folder for the output files")
    args = parser.parse_args(argv)
    if args.data_dir is None:
        parser.error(f"--data-dir is required when ${DATA_DIR_ENV} is not set")
    run(args.data_dir, args.out)


if __name__ == "__main__":
    main()
