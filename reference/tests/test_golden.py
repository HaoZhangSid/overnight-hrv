import json
import math
from datetime import date, timedelta

import pytest

from overnight_hrv import golden
from overnight_hrv.baseline import BaselineParams, NightlyRmssd, assess_baseline
from overnight_hrv.golden import GOLDEN_DIR, GOLDEN_FILES, render

# NumPy's log and exp can differ in the last bit between platforms, so a golden file
# generated on Windows does not match one generated on Linux byte for byte. Numbers therefore only
# need to agree to this relative tolerance, which is far tighter than any tolerance the Java tests
# use. Everything else (statuses, counts, dates, keys) must match exactly.
CROSS_PLATFORM_RELATIVE_TOLERANCE = 1e-12


@pytest.mark.parametrize("file_name", sorted(GOLDEN_FILES))
def test_committed_golden_file_matches_the_reference_implementation(file_name: str) -> None:
    expected = json.loads(render(GOLDEN_FILES[file_name]()))
    actual = json.loads((GOLDEN_DIR / file_name).read_text(encoding="utf-8"))

    mismatch = _first_mismatch(actual, expected, path="$")

    assert mismatch is None, (
        f"golden/{file_name} is stale at {mismatch}; "
        "run `python -m overnight_hrv.golden` and review the diff"
    )


def test_explanation_golden_file_contains_the_spec_worked_example() -> None:
    vectors = json.loads((GOLDEN_DIR / "explanation.json").read_text(encoding="utf-8"))
    case = next(
        c for c in vectors["cases"] if c["name"] == "status explanation spec worked example"
    )

    rows = [
        (e["date"][-2:], e["status"], e["reason"], e["compared_with_date"])
        for e in case["expected"]
    ]
    assert rows == [
        ("01", "BASELINE_LEARNING", "STILL_LEARNING", None),
        ("02", "BASELINE_LEARNING", "STILL_LEARNING", None),
        ("03", "BASELINE_LEARNING", "STILL_LEARNING", None),
        ("04", "BASELINE_LEARNING", "STILL_LEARNING", None),
        ("05", "BELOW_NORMAL", "FIRST_COMPARISON", None),
        ("06", "WITHIN_NORMAL", "BASELINE_MOVED", "2027-03-05"),
        ("07", "NO_MEASUREMENT", "NOT_MEASURED", None),
        ("08", "BELOW_NORMAL", "VALUE_MOVED", "2027-03-06"),
        ("09", "WITHIN_NORMAL", "VALUE_MOVED", "2027-03-08"),
    ]
    on_old_range = [e["status_on_previous_baseline"] for e in case["expected"]]
    assert on_old_range[5:] == ["BELOW_NORMAL", None, "BELOW_NORMAL", "WITHIN_NORMAL"]


def test_explanation_generator_refuses_a_value_on_the_previous_night_boundary(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    params = BaselineParams(min_baseline_nights=4)
    start = date(2027, 3, 1)
    nights = [
        NightlyRmssd(start + timedelta(days=i), v) for i, v in enumerate((50, 40, 45, 60, 35))
    ]
    # Tonight sits exactly on the 5 March lower boundary, but clear of its own range.
    previous_lower = assess_baseline(nights, params)[-1].lower_millis
    nights.append(NightlyRmssd(start + timedelta(days=5), previous_lower))
    tonight = assess_baseline(nights, params)[-1]
    assert golden.distance_to_nearest_boundary(tonight) > 1e-3
    monkeypatch.setattr(
        golden, "_explanation_inputs", lambda: [("on the boundary", nights, params)]
    )

    with pytest.raises(ValueError, match="too close to a range boundary"):
        golden.build_explanation_vectors()


def test_numbers_may_differ_in_the_last_bits_but_not_more() -> None:
    assert _first_mismatch(0.03506562045526951, 0.03506562045526973, path="$") is None
    assert _first_mismatch(0.0350656204, 0.0350656205, path="$") == "$"
    assert _first_mismatch(250, 251, path="$") == "$"
    assert _first_mismatch({"status": "OK"}, {"status": "LOW"}, path="$") == "$.status"


def _first_mismatch(actual: object, expected: object, path: str) -> str | None:
    """Returns the JSON path of the first difference, or None when the values agree."""
    if isinstance(actual, float) or isinstance(expected, float):
        both_numbers = all(
            isinstance(value, int | float) and not isinstance(value, bool)
            for value in (actual, expected)
        )
        agree = both_numbers and math.isclose(
            actual, expected, rel_tol=CROSS_PLATFORM_RELATIVE_TOLERANCE, abs_tol=0.0
        )
        return None if agree else path
    if isinstance(actual, dict) and isinstance(expected, dict):
        if actual.keys() != expected.keys():
            return path
        for key in expected:
            mismatch = _first_mismatch(actual[key], expected[key], f"{path}.{key}")
            if mismatch is not None:
                return mismatch
        return None
    if isinstance(actual, list) and isinstance(expected, list):
        if len(actual) != len(expected):
            return path
        for index, (actual_item, expected_item) in enumerate(zip(actual, expected, strict=True)):
            mismatch = _first_mismatch(actual_item, expected_item, f"{path}[{index}]")
            if mismatch is not None:
                return mismatch
        return None
    return None if actual == expected else path
