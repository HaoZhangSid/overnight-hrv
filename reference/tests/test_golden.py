import pytest

from overnight_hrv.golden import GOLDEN_DIR, GOLDEN_FILES, render


@pytest.mark.parametrize("file_name", sorted(GOLDEN_FILES))
def test_committed_golden_file_matches_the_reference_implementation(file_name: str) -> None:
    expected = render(GOLDEN_FILES[file_name]())
    actual = (GOLDEN_DIR / file_name).read_text(encoding="utf-8")

    assert actual == expected, (
        f"golden/{file_name} is stale; run `python -m overnight_hrv.golden` and review the diff"
    )
