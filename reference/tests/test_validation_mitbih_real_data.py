"""Regression check against the real MIT-BIH files; skipped unless MITDB_DIR names their folder."""

import os
from pathlib import Path

import pytest

from overnight_hrv.validation.mitbih import DATA_DIR_ENV, evaluate_record, load_annotations

DATA_DIR = os.environ.get(DATA_DIR_ENV)

pytestmark = pytest.mark.skipif(
    not DATA_DIR, reason=f"set {DATA_DIR_ENV} to the MIT-BIH folder to run"
)


def test_record_100_matches_the_published_validation() -> None:
    pytest.importorskip("wfdb")

    result = evaluate_record(load_annotations(Path(DATA_DIR), "100"))

    assert result.interval_count == 2272
    assert result.clean_nn_count == 2204
    assert result.rmssd_true_millis == pytest.approx(27.5, abs=0.05)
    assert result.rmssd_raw_millis == pytest.approx(63.2, abs=0.05)
    assert result.rmssd_detector_status == "OK"
