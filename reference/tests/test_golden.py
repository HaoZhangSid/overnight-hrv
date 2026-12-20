import json
import math

import pytest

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
