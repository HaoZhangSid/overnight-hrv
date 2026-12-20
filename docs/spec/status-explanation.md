# Algorithm specification: status explanation

- Version: 1
- Status: specified; reference implemented in Python and Java

## Purpose

The [personal baseline](personal-baseline.md) gives every night a status such as `BELOW_NORMAL`.
When the status changes from one night to the next, there are two possible mechanical causes:
tonight's RMSSD moved, or the baseline it is compared against moved. They need different
messages. A status that flips from below to within normal while the value barely changed is not
"you recovered"; it is "your normal range moved".

This step attaches one reason code to every assessment. It only describes how the numbers moved.
It never claims why: illness, alcohol, stress, training load and sleep quality are all outside
what RR intervals alone can tell.

## Input

The assessments produced by the personal baseline step for one sequence of nights, in date order,
including each night's normal range (lower and upper boundary) when established.

## Output

One explanation per assessment:

| Field                      | Meaning                                                    |
| -------------------------- | ---------------------------------------------------------- |
| `status`                   | Tonight's status, copied from its assessment               |
| `reason`                   | One reason code from the table below                       |
| `comparedWithDate`         | Date of the previous comparable night; compared reasons    |
| `previousStatus`           | Status of that night; compared reasons                     |
| `statusOnPreviousBaseline` | Tonight's status against that night's range; moved reasons |

The **moved reasons** are `VALUE_MOVED`, `BASELINE_MOVED` and `VALUE_AND_BASELINE_MOVED`. The
**compared reasons** are `UNCHANGED` and the three moved reasons. For any other reason the field
is empty.

| Reason                     | Meaning                                                         |
| -------------------------- | --------------------------------------------------------------- |
| `NOT_MEASURED`             | Tonight has no RMSSD                                            |
| `STILL_LEARNING`           | Tonight's baseline is not established yet                       |
| `FIRST_COMPARISON`         | Tonight is compared, but no earlier night was                   |
| `UNCHANGED`                | Same status as the previous comparable night                    |
| `VALUE_MOVED`              | Tonight's value alone explains the new status                   |
| `BASELINE_MOVED`           | Tonight's value would have kept the old status; the range moved |
| `VALUE_AND_BASELINE_MOVED` | Neither alone explains it; both moved                           |

A **comparable** night is one whose status is `BELOW_NORMAL`, `WITHIN_NORMAL` or `ABOVE_NORMAL`.

## Algorithm

For each night `t`, let `p` be the previous comparable night: the most recent earlier night in the
sequence that is comparable, with no `BASELINE_LEARNING` night between it and `t`.

- Nights that were not measured are skipped, so one missed night does not hide a change that
  happened across it.
- A learning night starts the comparison over: the baseline had to be learned again, so the
  first established night after it has no `p` and gets `FIRST_COMPARISON`.

This keeps `p` recent without a new parameter. If `t`'s baseline is established, its window holds
at least `minBaselineNights` measured nights. Each of them is either comparable, so `p` is no
older than it, or learning, so `p` was reset after it. Either way `p` lies within `windowDays` of
`t`.

Decide the reason in this order:

1. `NOT_MEASURED` if `t`'s status is `NO_MEASUREMENT`.
2. `STILL_LEARNING` if `t`'s status is `BASELINE_LEARNING`.
3. `FIRST_COMPARISON` if there is no `p`.
4. `UNCHANGED` if `t` and `p` have the same status.
5. Otherwise compute the **counterfactual** status `S_cf`: classify `ln(rmssd_t)` against
   `ln(lower_p)` and `ln(upper_p)`, the boundaries of `p`'s published range, with the same rule as
   the personal baseline step (the boundaries themselves count as within). Then:
   - `VALUE_MOVED` if `S_cf` equals `t`'s status;
   - `BASELINE_MOVED` if `S_cf` equals `p`'s status;
   - `VALUE_AND_BASELINE_MOVED` otherwise. Then `S_cf` is the third status: judged against the
     old range, tonight's value lands on the other side from both statuses. For example, below
     to within normal while the value is above the old range, or below to above normal while the
     value is within the old range.

   After step 4 the two statuses differ, so `S_cf` cannot equal both, and the order of the
   `VALUE_MOVED` and `BASELINE_MOVED` checks does not matter.

The counterfactual answers one fixed question: "would tonight's value alone, judged against the
old range, give the new status?" Checking the value first is a convention; the other order
("would the new range alone change the old value's status?") can give a different answer when both
moved, and the specification fixes this order so that all implementations agree.

### Numerical reproducibility

Reasons must match exactly across implementations. The counterfactual is a second range
comparison, so the golden test generator extends the existing rule: it refuses any case where
`ln(rmssd_t)` lies within `1e-9` of a boundary of `t`'s range **or** of `p`'s range. The
published boundaries are in milliseconds, so the counterfactual takes their logarithm again; that
round trip changes at most the last bits and is covered by the same clearance.

## Worked example

With `minBaselineNights = 4` and the other defaults, nights on 1–9 March 2027:

| Date  | RMSSD | Status              | Range (ms)    | Reason             | Compared with | On old range    |
| ----- | ----- | ------------------- | ------------- | ------------------ | ------------- | --------------- |
| 1 Mar | 50    | `BASELINE_LEARNING` |               | `STILL_LEARNING`   |               |                 |
| 2 Mar | 40    | `BASELINE_LEARNING` |               | `STILL_LEARNING`   |               |                 |
| 3 Mar | 45    | `BASELINE_LEARNING` |               | `STILL_LEARNING`   |               |                 |
| 4 Mar | 60    | `BASELINE_LEARNING` |               | `STILL_LEARNING`   |               |                 |
| 5 Mar | 35    | `BELOW_NORMAL`      | 40.59 – 57.26 | `FIRST_COMPARISON` |               |                 |
| 6 Mar | 38    | `WITHIN_NORMAL`     | 36.78 – 55.59 | `BASELINE_MOVED`   | 5 Mar         | `BELOW_NORMAL`  |
| 7 Mar | –     | `NO_MEASUREMENT`    | 36.04 – 53.54 | `NOT_MEASURED`     |               |                 |
| 8 Mar | 33    | `BELOW_NORMAL`      | 36.04 – 53.54 | `VALUE_MOVED`      | 6 Mar         | `BELOW_NORMAL`  |
| 9 Mar | 44    | `WITHIN_NORMAL`     | 34.16 – 52.05 | `VALUE_MOVED`      | 8 Mar         | `WITHIN_NORMAL` |

6 March is the case this step exists for. 38 ms is barely higher than 35 ms and still below the
5 March range of 40.59 – 57.26 ms. The status became `WITHIN_NORMAL` only because the low 5 March
night entered the baseline and pulled the range down to 36.78 – 55.59 ms. A caller can say "within
your range, but your range has dropped" instead of "back to normal".

8 March is compared with 6 March, not with the unmeasured 7 March.

## Known limitations and future work

- A value just inside a boundary and one just outside get different reasons, although the
  difference is noise. A "borderline" flag (distance to the nearest boundary in standard
  deviations) is a candidate for a later version.
- `UNCHANGED` says nothing about how far apart the two nights are. After unmeasured nights, `p`
  can be up to `windowDays` before `t`.
- Only the previous comparable night is considered. Gradual drifts over many nights, where every
  single step is `UNCHANGED`, are not described.
- `NOT_MEASURED` does not yet say why the night has no value (too few valid pairs, too many
  artifacts, or no recording). That needs the night input to carry the reason; see
  `docs/features/explanation.md`.

## References

- The decomposition is an engineering choice for this library, not a published method. See
  [ADR 0003](../adr/0003-closed-reason-codes-for-status-changes.md).
