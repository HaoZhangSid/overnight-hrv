from datetime import date, timedelta

import pytest

from overnight_hrv.baseline import (
    BaselineAssessment,
    BaselineParams,
    BaselineStatus,
    NightlyRmssd,
    assess_baseline,
)
from overnight_hrv.explanation import (
    ExplanationReason,
    StatusExplanation,
    distance_to_previous_boundary,
    explain_status_changes,
)

START = date(2027, 3, 1)
FOUR = BaselineParams(min_baseline_nights=4)
# The spec's first four nights: they give 5 March a range of 40.59 - 57.26 ms.
LEARNING = (50, 40, 45, 60)

Reason = ExplanationReason
Status = BaselineStatus


def explain(*rmssd: float | None, params: BaselineParams = FOUR) -> list[StatusExplanation]:
    nights = [NightlyRmssd(START + timedelta(days=i), value) for i, value in enumerate(rmssd)]
    return explain_status_changes(assess_baseline(nights, params))


def reasons(*rmssd: float | None) -> list[ExplanationReason]:
    return [e.reason for e in explain(*rmssd)]


def test_worked_example_from_the_spec() -> None:
    result = explain(*LEARNING, 35, 38, None, 33, 44)

    assert [e.reason for e in result] == [
        *[Reason.STILL_LEARNING] * 4,
        Reason.FIRST_COMPARISON,
        Reason.BASELINE_MOVED,
        Reason.NOT_MEASURED,
        Reason.VALUE_MOVED,
        Reason.VALUE_MOVED,
    ]
    assert result[5] == StatusExplanation(
        date(2027, 3, 6),
        Status.WITHIN_NORMAL,
        Reason.BASELINE_MOVED,
        compared_with_date=date(2027, 3, 5),
        previous_status=Status.BELOW_NORMAL,
        status_on_previous_baseline=Status.BELOW_NORMAL,
    )
    assert result[7].compared_with_date == date(2027, 3, 6)
    assert result[8].compared_with_date == date(2027, 3, 8)
    assert result[8].status_on_previous_baseline is Status.WITHIN_NORMAL


def test_every_assessment_gets_one_explanation_with_its_date() -> None:
    result = explain(*LEARNING, 35, 38)

    assert [e.date for e in result] == [START + timedelta(days=i) for i in range(6)]


def test_empty_input_gives_no_explanations() -> None:
    assert explain_status_changes([]) == []


def test_single_night_is_still_learning() -> None:
    assert reasons(50) == [Reason.STILL_LEARNING]


def test_all_nights_unmeasured_are_not_measured() -> None:
    assert reasons(None, None, None) == [Reason.NOT_MEASURED] * 3


def test_assessments_must_be_in_strictly_increasing_date_order() -> None:
    nights = [NightlyRmssd(START + timedelta(days=i), value) for i, value in enumerate(LEARNING)]
    assessments = assess_baseline(nights, FOUR)

    with pytest.raises(ValueError, match="strictly increasing"):
        explain_status_changes([assessments[1], assessments[0]])


def test_missing_night_is_not_measured() -> None:
    assert reasons(*LEARNING, None)[-1] is Reason.NOT_MEASURED


def test_night_before_the_baseline_is_established_is_still_learning() -> None:
    assert reasons(50, 40, 45) == [Reason.STILL_LEARNING] * 3


def test_first_compared_night_has_nothing_to_compare_with() -> None:
    assert reasons(*LEARNING, 48)[-1] is Reason.FIRST_COMPARISON


def test_same_status_as_the_previous_comparable_night_is_unchanged() -> None:
    tonight = explain(*LEARNING, 48, 49)[-1]

    assert tonight == StatusExplanation(
        date(2027, 3, 6),
        Status.WITHIN_NORMAL,
        Reason.UNCHANGED,
        compared_with_date=date(2027, 3, 5),
        previous_status=Status.WITHIN_NORMAL,
    )


def test_status_explained_by_tonight_value_alone_is_value_moved() -> None:
    # 5 March is within normal; 30 ms is below both the old and the new range.
    tonight = explain(*LEARNING, 48, 30)[-1]

    assert tonight.reason is Reason.VALUE_MOVED
    assert tonight.status_on_previous_baseline is Status.BELOW_NORMAL


def test_status_explained_by_the_range_alone_is_baseline_moved() -> None:
    # 38 ms is still below the 5 March range, but the low 5 March night pulled the range down.
    tonight = explain(*LEARNING, 35, 38)[-1]

    assert tonight.reason is Reason.BASELINE_MOVED
    assert tonight.status_on_previous_baseline is Status.BELOW_NORMAL


def test_value_against_the_old_range_on_the_far_side_is_value_and_baseline_moved() -> None:
    # 5 March is below normal. 56.5 ms is above the new range (36.78 - 55.59 ms) but within the
    # old one (40.59 - 57.26 ms), so neither the value nor the range alone explains the change.
    result = explain(*LEARNING, 35, 56.5)

    assert result[-1] == StatusExplanation(
        date(2027, 3, 6),
        Status.ABOVE_NORMAL,
        Reason.VALUE_AND_BASELINE_MOVED,
        compared_with_date=date(2027, 3, 5),
        previous_status=Status.BELOW_NORMAL,
        status_on_previous_baseline=Status.WITHIN_NORMAL,
    )


def test_below_to_within_can_be_value_and_baseline_moved() -> None:
    # 5 March (26 ms) is below normal and widens the range to 31.13 - 58.31 ms. 58 ms is within
    # the new range but above the old one (40.59 - 57.26 ms): no jump across the whole range.
    tonight = explain(*LEARNING, 26, 58)[-1]

    assert tonight.reason is Reason.VALUE_AND_BASELINE_MOVED
    assert tonight.previous_status is Status.BELOW_NORMAL
    assert tonight.status_on_previous_baseline is Status.ABOVE_NORMAL


def test_within_to_above_is_value_moved_when_the_value_is_above_the_old_range() -> None:
    tonight = explain(*LEARNING, 48, 58)[-1]

    assert tonight.reason is Reason.VALUE_MOVED
    assert tonight.status_on_previous_baseline is Status.ABOVE_NORMAL


def test_above_to_within_is_baseline_moved_when_the_high_night_raised_the_range() -> None:
    # 58 ms on 5 March is above normal and raises the 6 March range to 42.18 - 59.32 ms.
    tonight = explain(*LEARNING, 58, 58)[-1]

    assert tonight.reason is Reason.BASELINE_MOVED
    assert tonight.status_on_previous_baseline is Status.ABOVE_NORMAL


def test_above_to_below_can_be_value_and_baseline_moved() -> None:
    # 41 ms is within the old range (40.59 - 57.26 ms) but below the raised one (42.18 - 59.32 ms).
    tonight = explain(*LEARNING, 58, 41)[-1]

    assert tonight.reason is Reason.VALUE_AND_BASELINE_MOVED
    assert tonight.previous_status is Status.ABOVE_NORMAL
    assert tonight.status_on_previous_baseline is Status.WITHIN_NORMAL


def night_with_range(
    day: int, rmssd: float, status: BaselineStatus, lower: float, upper: float
) -> BaselineAssessment:
    """A night with a hand-made range, to put a value exactly on an old boundary."""
    typical = (lower * upper) ** 0.5
    return BaselineAssessment(
        date(2027, 3, day), status, rmssd, 7, typical, lower, upper, rmssd / typical - 1
    )


def test_value_on_the_old_lower_boundary_counts_as_within() -> None:
    previous = night_with_range(5, 45.0, Status.WITHIN_NORMAL, 40.0, 50.0)
    tonight = night_with_range(6, 40.0, Status.BELOW_NORMAL, 42.0, 52.0)

    explanation = explain_status_changes([previous, tonight])[1]

    assert explanation.reason is Reason.BASELINE_MOVED
    assert explanation.status_on_previous_baseline is Status.WITHIN_NORMAL


def test_value_on_the_old_upper_boundary_counts_as_within() -> None:
    previous = night_with_range(5, 45.0, Status.WITHIN_NORMAL, 40.0, 50.0)
    tonight = night_with_range(6, 50.0, Status.ABOVE_NORMAL, 38.0, 48.0)

    explanation = explain_status_changes([previous, tonight])[1]

    assert explanation.reason is Reason.BASELINE_MOVED
    assert explanation.status_on_previous_baseline is Status.WITHIN_NORMAL


def test_every_explanation_carries_the_night_status() -> None:
    nights = [NightlyRmssd(START + timedelta(days=i), v) for i, v in enumerate((*LEARNING, 35))]
    assessments = assess_baseline(nights, FOUR)

    explanations = explain_status_changes(assessments)

    assert [e.status for e in explanations] == [a.status for a in assessments]


def test_narrower_normal_range_can_change_the_reason() -> None:
    narrow = BaselineParams(min_baseline_nights=4, normal_range_width_sd=0.5)

    assert reasons(*LEARNING, 44, 48)[-1] is Reason.UNCHANGED
    # With half the width, 44 ms on 5 March is below 44.23 ms, so 48 ms tonight is a change.
    assert explain(*LEARNING, 44, 48, params=narrow)[-1].reason is Reason.VALUE_MOVED


def test_unmeasured_nights_are_skipped_when_finding_the_previous_night() -> None:
    tonight = explain(*LEARNING, 35, None, None, 33)[-1]

    assert tonight.reason is Reason.UNCHANGED
    assert tonight.compared_with_date == date(2027, 3, 5)


def after_long_gap(*rmssd_after_gap: float) -> list[BaselineAssessment]:
    """The spec's first five nights, then a 25-day gap, then the given nights."""
    nights = [NightlyRmssd(START + timedelta(days=i), v) for i, v in enumerate((*LEARNING, 35))]
    after_gap = START + timedelta(days=30)
    nights += [
        NightlyRmssd(after_gap + timedelta(days=i), v) for i, v in enumerate(rmssd_after_gap)
    ]
    return assess_baseline(nights, FOUR)


def test_learning_night_starts_the_comparison_over() -> None:
    # After the gap the 28-day window holds fewer than four measured nights, so the baseline is
    # learning again for four nights. The next established night is not compared with 5 March.
    result = explain_status_changes(after_long_gap(45, 50, 40, 55, 33))

    assert [e.reason for e in result[5:9]] == [Reason.STILL_LEARNING] * 4
    assert result[9].reason is Reason.FIRST_COMPARISON
    assert result[9].compared_with_date is None


def test_previous_comparable_night_is_never_older_than_the_window() -> None:
    assessments = after_long_gap(45, 50, 40, 55, 33, None, 47, 60)

    compared = [e for e in explain_status_changes(assessments) if e.compared_with_date is not None]

    assert compared
    for explanation in compared:
        age = explanation.date - explanation.compared_with_date
        assert age <= timedelta(days=FOUR.window_days)


def test_only_compared_nights_carry_a_compared_with_date_and_previous_status() -> None:
    result = explain(*LEARNING, 48, None, 49)

    for explanation in result[:6]:
        assert explanation.compared_with_date is None
        assert explanation.previous_status is None
        assert explanation.status_on_previous_baseline is None
    assert result[6].compared_with_date is not None
    assert result[6].previous_status is not None


def test_distance_to_previous_boundary_uses_the_previous_night_range() -> None:
    nights = [NightlyRmssd(START + timedelta(days=i), v) for i, v in enumerate((*LEARNING, 35, 38))]
    assessments = assess_baseline(nights, FOUR)

    distance = distance_to_previous_boundary(assessments[5], assessments[4])

    # ln(40.59) - ln(38): the 5 March lower boundary is the nearer one.
    assert distance is not None
    assert abs(distance - 0.0659) < 1e-4


def test_distance_to_previous_boundary_is_none_without_a_value_or_a_range() -> None:
    nights = [NightlyRmssd(START + timedelta(days=i), v) for i, v in enumerate((*LEARNING, None))]
    assessments = assess_baseline(nights, FOUR)

    assert distance_to_previous_boundary(assessments[4], assessments[3]) is None
    assert distance_to_previous_boundary(assessments[3], assessments[2]) is None
