import json
import math

from overnight_hrv.baseline import BaselineStatus, assess_baseline
from overnight_hrv.demo import DATA_FILE, JS_PREFIX, build_demo_data, build_scenarios, render
from overnight_hrv.explanation import (
    ExplanationReason,
    distance_to_previous_boundary,
    explain_status_changes,
)

NIGHT_KEYS = {
    "date",
    "rmssd_millis",
    "status",
    "baseline_night_count",
    "typical_millis",
    "lower_millis",
    "upper_millis",
    "relative_deviation",
    "reason",
    "compared_with_date",
    "previous_status",
    "status_on_previous_baseline",
}
CLEAR_FLIP_LN_DISTANCE = 0.05


def _scenario(data: dict, scenario_id: str) -> dict:
    return next(s for s in data["scenarios"] if s["id"] == scenario_id)


def _focus_night(scenario: dict) -> dict:
    return next(n for n in scenario["nights"] if n["date"] == scenario["focus_date"])


def test_scenario_ids_are_unique_and_the_spec_example_comes_first() -> None:
    ids = [s["id"] for s in build_demo_data()["scenarios"]]

    assert len(ids) == len(set(ids))
    assert ids[0] == "spec-example"


def test_every_night_has_exactly_the_schema_keys() -> None:
    for scenario in build_demo_data()["scenarios"]:
        for night in scenario["nights"]:
            assert set(night) == NIGHT_KEYS, (scenario["id"], night["date"])


def test_every_focus_date_is_one_of_the_scenario_nights() -> None:
    for scenario in build_demo_data()["scenarios"]:
        assert scenario["focus_date"] in {n["date"] for n in scenario["nights"]}, scenario["id"]


def test_focus_nights_show_what_their_scenario_is_about() -> None:
    data = build_demo_data()
    focus = {s["id"]: _focus_night(s) for s in data["scenarios"]}

    assert focus["spec-example"]["date"] == "2027-03-06"
    assert focus["normal"]["reason"] == "VALUE_MOVED"
    assert (focus["five-low-nights"]["reason"], focus["five-low-nights"]["status"]) == (
        "VALUE_MOVED",
        "BELOW_NORMAL",
    )
    assert focus["long-break"]["reason"] == "FIRST_COMPARISON"
    missed = _scenario(data, "missed-nights")
    index = missed["nights"].index(focus["missed-nights"])
    assert missed["nights"][index - 1]["reason"] == "NOT_MEASURED"


def test_range_moved_focus_night_flips_clearly_because_the_baseline_moved() -> None:
    scenario = next(s for s in build_scenarios() if s.id == "range-moved")
    assessments = assess_baseline(scenario.nights, scenario.params)
    explanations = explain_status_changes(assessments)
    focus_date = scenario.focus(explanations)
    by_date = {a.date: a for a in assessments}
    explanation = next(e for e in explanations if e.date == focus_date)

    assert explanation.reason is ExplanationReason.BASELINE_MOVED
    assert explanation.previous_status is BaselineStatus.BELOW_NORMAL
    assert explanation.status is BaselineStatus.WITHIN_NORMAL
    distance = distance_to_previous_boundary(
        by_date[focus_date], by_date[explanation.compared_with_date]
    )
    assert distance >= CLEAR_FLIP_LN_DISTANCE
    tonight = by_date[focus_date].rmssd_millis
    previous = by_date[explanation.compared_with_date].rmssd_millis
    assert abs(math.log(tonight / previous)) < CLEAR_FLIP_LN_DISTANCE, (
        "the value itself barely moved"
    )


def test_spec_example_matches_the_table_in_the_spec() -> None:
    scenario = _scenario(build_demo_data(), "spec-example")

    rows = [
        (n["date"], n["reason"], n["compared_with_date"], n["status_on_previous_baseline"])
        for n in scenario["nights"]
    ]

    assert scenario["params"]["min_baseline_nights"] == 4
    assert rows == [
        ("2027-03-01", "STILL_LEARNING", None, None),
        ("2027-03-02", "STILL_LEARNING", None, None),
        ("2027-03-03", "STILL_LEARNING", None, None),
        ("2027-03-04", "STILL_LEARNING", None, None),
        ("2027-03-05", "FIRST_COMPARISON", None, None),
        ("2027-03-06", "BASELINE_MOVED", "2027-03-05", "BELOW_NORMAL"),
        ("2027-03-07", "NOT_MEASURED", None, None),
        ("2027-03-08", "VALUE_MOVED", "2027-03-06", "BELOW_NORMAL"),
        ("2027-03-09", "VALUE_MOVED", "2027-03-08", "WITHIN_NORMAL"),
    ]
    sixth = scenario["nights"][5]
    assert (sixth["lower_millis"], sixth["upper_millis"]) == (36.78, 55.59)


def test_rendered_file_is_a_js_assignment_of_json() -> None:
    text = render(build_demo_data())

    assert text.startswith(JS_PREFIX)
    assert text.endswith(";\n")
    data = json.loads(text.removeprefix(JS_PREFIX).removesuffix(";\n"))
    assert data["synthetic"] is True


def test_committed_data_file_is_up_to_date() -> None:
    committed = DATA_FILE.read_text(encoding="utf-8")

    assert json.loads(committed.removeprefix(JS_PREFIX).removesuffix(";\n")) == build_demo_data(), (
        "demo/data.js is stale; run `python -m overnight_hrv.demo`"
    )


def test_page_knows_every_status_and_reason() -> None:
    page = (DATA_FILE.parent / "index.html").read_text(encoding="utf-8")

    names = [str(s) for s in BaselineStatus] + [str(r) for r in ExplanationReason]

    assert [name for name in names if name not in page] == []
