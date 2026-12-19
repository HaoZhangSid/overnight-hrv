from overnight_hrv.golden import ARTIFACT_DETECTION_FILE, build_artifact_detection_vectors, render


def test_committed_golden_file_matches_the_reference_implementation() -> None:
    expected = render(build_artifact_detection_vectors())
    actual = ARTIFACT_DETECTION_FILE.read_text(encoding="utf-8")

    assert actual == expected, (
        "golden/artifact-detection.json is stale; run `python -m overnight_hrv.golden` "
        "and review the diff"
    )
