"""Data for the interactive demo page, computed with this package's own algorithms.

Every scenario is synthetic. The script builds the nights, runs them through ``assess_baseline``
and ``explain_status_changes``, and writes ``demo/data.js`` in the format described in
``demo/SCHEMA.md``. Regenerate with ``python -m overnight_hrv.demo``.
"""

import argparse
import dataclasses
import json
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np

from overnight_hrv.baseline import (
    BaselineAssessment,
    BaselineParams,
    BaselineStatus,
    NightlyRmssd,
    assess_baseline,
)
from overnight_hrv.explanation import ExplanationReason, StatusExplanation, explain_status_changes
from overnight_hrv.synthetic import nightly_rmssd_series

DATA_FILE = Path(__file__).resolve().parents[3] / "demo" / "data.js"
GENERATED_BY = "python -m overnight_hrv.demo"
JS_PREFIX = "window.DEMO_DATA = "
START = date(2026, 3, 1)
DEFAULT_PARAMS = BaselineParams()
DISPLAY_DECIMALS = 2

# Picks the night the page selects first, given the explanations of all nights.
FocusRule = Callable[[list[StatusExplanation]], date]


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    description: str
    nights: list[NightlyRmssd]
    focus: FocusRule
    params: BaselineParams = DEFAULT_PARAMS


def _consecutive(values: list[float | None], start: date = START) -> list[NightlyRmssd]:
    return [
        NightlyRmssd(start + timedelta(days=i), None if v is None else float(v))
        for i, v in enumerate(values)
    ]


def _series(
    count: int, seed: int, *, typical_millis: float = 45.0, log_sd: float = 0.08
) -> list[float]:
    return list(
        nightly_rmssd_series(count, typical_millis=typical_millis, log_sd=log_sd, seed=seed)
    )


# Focus rules ----------------------------------------------------------------------------------


def _on(day: date) -> FocusRule:
    return lambda explanations: day


def _nth_with_reason(reason: ExplanationReason, n: int = 1) -> FocusRule:
    return lambda explanations: [e.date for e in explanations if e.reason is reason][n - 1]


def _first_compared_across_unmeasured(explanations: list[StatusExplanation]) -> date:
    """The first night compared with a night before an unmeasured one."""
    return next(
        tonight.date
        for yesterday, tonight in zip(explanations, explanations[1:], strict=False)
        if yesterday.reason is ExplanationReason.NOT_MEASURED
        and tonight.compared_with_date is not None
    )


# Scenarios ------------------------------------------------------------------------------------

NORMAL_NIGHTS = 60


def _normal() -> Scenario:
    return Scenario(
        id="normal",
        title="A normal two months",
        description=(
            f"{NORMAL_NIGHTS} nights from a stable person with ordinary night-to-night noise. "
            "The normal range is ±1 SD, so about 1 night in 3 falls outside it (roughly 1 in 6 "
            "on each side) purely by chance. Statuses therefore change often, and that is "
            "expected."
        ),
        nights=_consecutive(_series(NORMAL_NIGHTS, seed=101)),
        focus=_nth_with_reason(ExplanationReason.VALUE_MOVED),
    )


LOW_NIGHTS_FIRST = 40
LOW_NIGHTS = 5
LOW_NIGHTS_FACTOR = 0.7
LOW_NIGHTS_TOTAL = 70


def _five_low_nights() -> Scenario:
    values = _series(LOW_NIGHTS_TOTAL, seed=107)
    for i in range(LOW_NIGHTS_FIRST, LOW_NIGHTS_FIRST + LOW_NIGHTS):
        values[i] *= LOW_NIGHTS_FACTOR
    return Scenario(
        id="five-low-nights",
        title="Five low nights",
        description=(
            f"{LOW_NIGHTS_FIRST} usual nights, then {LOW_NIGHTS} nights about "
            f"{1 - LOW_NIGHTS_FACTOR:.0%} lower, then back to the usual level. The library only "
            "sees the numbers, not the cause."
        ),
        nights=_consecutive(values),
        focus=_on(START + timedelta(days=LOW_NIGHTS_FIRST)),
    )


MISSED_TOTAL = 75
MISSED_SHARE = 0.15


def _missed_nights() -> Scenario:
    values: list[float | None] = list(_series(MISSED_TOTAL, seed=103))
    rng = np.random.default_rng(1103)
    for i in np.flatnonzero(rng.random(MISSED_TOTAL) < MISSED_SHARE):
        values[i] = None
    return Scenario(
        id="missed-nights",
        title="Watch not worn some nights",
        description=(
            f"A stable person who did not wear the watch on about {MISSED_SHARE:.0%} of nights. "
            "Those nights are NOT_MEASURED, and each comparison skips them and goes to the "
            "previous comparable night (measured, with an established baseline)."
        ),
        nights=_consecutive(values),
        focus=_first_compared_across_unmeasured,
    )


BREAK_NIGHTS_EACH_SIDE = 30
BREAK_DAYS = 35


def _long_break() -> Scenario:
    before = _consecutive(_series(BREAK_NIGHTS_EACH_SIDE, seed=104))
    after_start = START + timedelta(days=BREAK_NIGHTS_EACH_SIDE + BREAK_DAYS)
    after = _consecutive(_series(BREAK_NIGHTS_EACH_SIDE, seed=105), start=after_start)
    return Scenario(
        id="long-break",
        title="A long break",
        description=(
            f"{BREAK_NIGHTS_EACH_SIDE} nights, then {BREAK_DAYS} days without the watch, longer "
            f"than the {DEFAULT_PARAMS.window_days}-day window, then {BREAK_NIGHTS_EACH_SIDE} "
            "more nights. The old nights have left the window, so the baseline is learned again "
            "and the first comparison starts over."
        ),
        nights=before + after,
        focus=_nth_with_reason(ExplanationReason.FIRST_COMPARISON, 2),
    )


# A drifting range moves only about drop / window_days in ln(RMSSD) per night, so a flip after
# consecutive nights lands within a hair of the old boundary. A break while the old, higher
# nights leave the window moves the range a long way at once, so the flip is unmistakable.
MOVED_USUAL_NIGHTS = 30
MOVED_DROP_FACTOR = 0.7
MOVED_LOW_NIGHTS_BEFORE_BREAK = 8
MOVED_BREAK_DAYS = 14
MOVED_TOTAL = 75
MOVED_RETURN_DAY = MOVED_USUAL_NIGHTS + MOVED_LOW_NIGHTS_BEFORE_BREAK + MOVED_BREAK_DAYS


def _range_moved() -> Scenario:
    usual = _series(MOVED_USUAL_NIGHTS, log_sd=0.05, seed=106)
    low = _series(
        MOVED_TOTAL - MOVED_USUAL_NIGHTS,
        typical_millis=45.0 * MOVED_DROP_FACTOR,
        log_sd=0.02,
        seed=1106,
    )
    values: list[float | None] = [*usual, *low]
    break_start = MOVED_USUAL_NIGHTS + MOVED_LOW_NIGHTS_BEFORE_BREAK
    for i in range(break_start, MOVED_RETURN_DAY):
        values[i] = None
    return Scenario(
        id="range-moved",
        title="When your range moves, not you",
        description=(
            f"{MOVED_USUAL_NIGHTS} usual nights, then the level drops by "
            f"{1 - MOVED_DROP_FACTOR:.0%} and stays there. After "
            f"{MOVED_LOW_NIGHTS_BEFORE_BREAK} low nights the watch stays off for "
            f"{MOVED_BREAK_DAYS} days while the old, higher nights leave the window. Back on the "
            "wrist the value is no better, yet it reads within normal: the range moved down to "
            "meet it."
        ),
        nights=_consecutive(values),
        focus=_on(START + timedelta(days=MOVED_RETURN_DAY)),
    )


SPEC_START = date(2027, 3, 1)
SPEC_MIN_BASELINE_NIGHTS = 4


def _spec_example() -> Scenario:
    return Scenario(
        id="spec-example",
        title="The worked example from the spec",
        description=(
            "The nine nights from docs/spec/status-explanation.md. Unlike the other scenarios it "
            f"needs only {SPEC_MIN_BASELINE_NIGHTS} nights to establish a baseline "
            f"(min_baseline_nights = {SPEC_MIN_BASELINE_NIGHTS})."
        ),
        nights=_consecutive([50, 40, 45, 60, 35, 38, None, 33, 44], start=SPEC_START),
        focus=_on(date(2027, 3, 6)),
        params=BaselineParams(min_baseline_nights=SPEC_MIN_BASELINE_NIGHTS),
    )


def build_scenarios() -> list[Scenario]:
    """The scenarios in page order; the first is shown by default."""
    return [
        _spec_example(),
        _normal(),
        _five_low_nights(),
        _missed_nights(),
        _long_break(),
        _range_moved(),
    ]


# Output ---------------------------------------------------------------------------------------


def _display(value: float | None) -> float | None:
    return None if value is None else round(value, DISPLAY_DECIMALS)


def _optional_str(value: BaselineStatus | date | None) -> str | None:
    if value is None:
        return None
    return value.isoformat() if isinstance(value, date) else str(value)


def _night_fields(assessment: BaselineAssessment, explanation: StatusExplanation) -> dict[str, Any]:
    return {
        "date": assessment.date.isoformat(),
        "rmssd_millis": _display(assessment.rmssd_millis),
        "status": str(assessment.status),
        "baseline_night_count": assessment.baseline_night_count,
        "typical_millis": _display(assessment.typical_millis),
        "lower_millis": _display(assessment.lower_millis),
        "upper_millis": _display(assessment.upper_millis),
        "relative_deviation": _display(assessment.relative_deviation),
        "reason": str(explanation.reason),
        "compared_with_date": _optional_str(explanation.compared_with_date),
        "previous_status": _optional_str(explanation.previous_status),
        "status_on_previous_baseline": _optional_str(explanation.status_on_previous_baseline),
    }


def _scenario_fields(scenario: Scenario) -> dict[str, Any]:
    assessments = assess_baseline(scenario.nights, scenario.params)
    explanations = explain_status_changes(assessments)
    return {
        "id": scenario.id,
        "title": scenario.title,
        "description": scenario.description,
        "params": dataclasses.asdict(scenario.params),
        "focus_date": scenario.focus(explanations).isoformat(),
        "nights": [_night_fields(a, e) for a, e in zip(assessments, explanations, strict=True)],
    }


def build_demo_data() -> dict[str, Any]:
    scenarios = [_scenario_fields(s) for s in build_scenarios()]
    reasons = Counter(night["reason"] for s in scenarios for night in s["nights"])
    missing = [str(r) for r in ExplanationReason if reasons[str(r)] == 0]
    if missing:
        raise ValueError(f"No demo scenario produces the reasons {missing}")
    return {
        "generated_by": GENERATED_BY,
        "synthetic": True,
        "params": dataclasses.asdict(DEFAULT_PARAMS),
        "scenarios": scenarios,
    }


def render(data: dict[str, Any]) -> str:
    return JS_PREFIX + json.dumps(data, indent=1) + ";\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Write the demo page's data file.")
    parser.add_argument("output", nargs="?", type=Path, default=DATA_FILE)
    output = parser.parse_args().output
    output.write_text(render(build_demo_data()), encoding="utf-8", newline="\n")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
