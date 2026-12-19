# Algorithm specification: RR interval artifact detection

- Version: 1
- Status: implemented in `reference/` (Python) and `java/` (Java)

## Purpose

Heart rate variability (HRV) metrics such as RMSSD are computed from successive differences of
normal-to-normal (NN) intervals: intervals between two normal heartbeats. Wearable sensors also
produce artifacts: a missed beat yields one interval about twice as long as its neighbours, an
extra detected beat splits one interval into two short ones, and motion can produce isolated
spikes. A single artifact can inflate RMSSD several times over, so every interval is labelled as
normal or artifact before any HRV metric is computed.

This step only labels intervals. It never removes, moves or invents beats. Later steps decide how
to use the labels: RMSSD uses only pairs of adjacent normal intervals, and data quality is the
share of normal intervals.

## Input

A sequence of RR intervals in milliseconds, in recording order. Every value is finite and greater
than zero (see ADR 0001). The sequence may be empty.

## Output

One status per input interval, in the same order:

| Status                       | Meaning                                                    |
| ---------------------------- | ---------------------------------------------------------- |
| `NORMAL`                     | The interval passed both checks                            |
| `OUT_OF_RANGE`               | Outside the physiologically plausible range (check 1)      |
| `DEVIATES_FROM_LOCAL_MEDIAN` | In range, but too far from its local median (check 2)      |

## Parameters

| Name                 | Default | Rationale                                                        |
| -------------------- | ------- | ---------------------------------------------------------------- |
| `minPlausibleMillis` | 300     | 200 beats per minute, above any resting or sleeping heart rate   |
| `maxPlausibleMillis` | 2000    | 30 beats per minute, below any healthy sleeping heart rate       |
| `relativeThreshold`  | 0.20    | The widely used "20 % rule" for ectopic and artifact beats        |
| `windowRadius`       | 5       | Up to 5 neighbours on each side: about 10 s of context at 60 bpm |

## Algorithm

For an input `rr[0..n-1]`:

1. **Range check.** `rr[i]` is `OUT_OF_RANGE` if `rr[i] < minPlausibleMillis` or
   `rr[i] > maxPlausibleMillis`. Both bounds are inclusive for normal values.
2. **Local median check**, for every interval that passed check 1:
   1. The neighbours of `i` are the indices `j` with `0 < |i - j| <= windowRadius` and
      `0 <= j < n`. The interval itself is not a neighbour, so it cannot pull the median towards
      itself.
   2. Of those neighbours, keep only the ones that passed check 1.
   3. If none remain, `rr[i]` is `NORMAL`: there is no context to judge it against.
   4. Otherwise let `m` be the median of the remaining neighbour values. For an even count, the
      median is the mean of the two middle values.
   5. `rr[i]` is `DEVIATES_FROM_LOCAL_MEDIAN` if `|rr[i] - m| > relativeThreshold * m`, otherwise
      `NORMAL`. A deviation of exactly the threshold is normal.

Check 2 uses neighbours flagged by check 2 itself; it is a single pass, not iterative. The median
is robust enough that one or two artifacts among up to ten neighbours do not move it much.

### Numerical reproducibility

Implementations must evaluate the comparison in step 2.5 exactly as written, in IEEE 754 double
precision: subtract, take the absolute value, then compare with `relativeThreshold * m`. Golden
test vectors compare statuses exactly, so every implementation must agree on every interval.

## Worked example

Input `[800, 810, 1600, 790, 805, 2500, 820]` with default parameters:

| i | rr   | Check 1 | Neighbours in range        | Median | Limit | Status                       |
| - | ---- | ------- | -------------------------- | ------ | ----- | ---------------------------- |
| 0 | 800  | pass    | 810, 1600, 790, 805        | 807.5  | 161.5 | `NORMAL`                     |
| 1 | 810  | pass    | 800, 1600, 790, 805, 820   | 805    | 161   | `NORMAL`                     |
| 2 | 1600 | pass    | 800, 810, 790, 805, 820    | 805    | 161   | `DEVIATES_FROM_LOCAL_MEDIAN` |
| 3 | 790  | pass    | 800, 810, 1600, 805, 820   | 810    | 162   | `NORMAL`                     |
| 4 | 805  | pass    | 800, 810, 1600, 790, 820   | 810    | 162   | `NORMAL`                     |
| 5 | 2500 | fail    | not evaluated              |        |       | `OUT_OF_RANGE`               |
| 6 | 820  | pass    | 810, 1600, 790, 805        | 807.5  | 161.5 | `NORMAL`                     |

Interval 2 is a typical missed beat: about twice its neighbours, yet inside the plausible range,
so only the local median check catches it.

## Known limitations and future work

- Short runs where most neighbours are artifacts (for example a burst of motion noise) can
  defeat the median. The data quality score built on these labels makes such stretches visible.
- Lipponen and Tarvainen (2019) classify artifacts into ectopic, missed, extra and long/short
  beats with time-varying thresholds, and correct them rather than only labelling them. That is a
  candidate for a later version.

## References

- Task Force of the European Society of Cardiology and the North American Society of Pacing and
  Electrophysiology (1996). Heart rate variability: standards of measurement, physiological
  interpretation and clinical use. *Circulation*, 93(5), 1043–1065.
- Lipponen, J. A., and Tarvainen, M. P. (2019). A robust algorithm for heart rate variability time
  series artefact correction using novel beat classification. *Journal of Medical Engineering &
  Technology*, 43(3), 173–181.
