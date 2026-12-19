# Algorithm specification: personal RMSSD baseline

- Version: 1
- Status: implemented in `reference/` (Python) and `java/` (Java)

## Purpose

Resting RMSSD differs several-fold between healthy people, so a single night's value says little
on its own. What matters is how tonight compares with the same person's recent normal. This step
builds a rolling personal baseline from previous nights and classifies each night as below,
within or above that person's normal range. It also reports how far tonight is from the typical
value, which later steps can turn into an explanation such as "18 % below your baseline".

## Input

A sequence of nights in strictly increasing date order. Each night has a calendar date and either
an overnight RMSSD in milliseconds (finite, greater than zero) or no measurement, for example when
[overnight RMSSD](overnight-rmssd.md) withheld the value. Dates may have gaps.

## Output

One assessment per input night, in the same order:

| Field                  | Meaning                                                                    |
| ---------------------- | -------------------------------------------------------------------------- |
| `date`                 | The night's date                                                           |
| `status`               | See the table below                                                        |
| `rmssdMillis`          | Tonight's RMSSD, if measured                                               |
| `baselineNightCount`   | Number of measured nights inside the baseline window                       |
| `typicalMillis`        | Centre of the baseline (geometric mean), if the baseline is established    |
| `lowerMillis`          | Lower end of the normal range, if the baseline is established              |
| `upperMillis`          | Upper end of the normal range, if the baseline is established              |
| `relativeDeviation`    | `rmssd / typical - 1`, if both are present; for example -0.18 is 18 % below |

| Status              | Meaning                                                                    |
| ------------------- | -------------------------------------------------------------------------- |
| `NO_MEASUREMENT`    | Tonight has no RMSSD. The baseline is still reported if established        |
| `BASELINE_LEARNING` | Fewer than `minBaselineNights` measured nights in the window: cold start   |
| `BELOW_NORMAL`      | Tonight is below the normal range                                          |
| `WITHIN_NORMAL`     | Tonight is inside the normal range, bounds included                        |
| `ABOVE_NORMAL`      | Tonight is above the normal range                                          |

## Parameters

| Name                 | Default | Rationale                                                               |
| -------------------- | ------- | ----------------------------------------------------------------------- |
| `windowDays`         | 28      | Four weeks: long enough to average out day-to-day noise, short enough to follow fitness changes |
| `minBaselineNights`  | 7       | One week of measured nights before any comparison is shown              |
| `normalRangeWidthSd` | 1.0     | Half-width of the normal range in standard deviations of ln(RMSSD)      |

`normalRangeWidthSd` is an engineering choice: with roughly normal ln(RMSSD), about two thirds of
ordinary nights fall inside the range, so "outside" is noteworthy without being alarming. It is a
parameter so that it can be tuned against real data.

## Algorithm

All statistics are computed on the natural logarithm of RMSSD. RMSSD is right-skewed, and
day-to-day changes are proportional rather than additive (a 10 ms drop matters more at 30 ms than
at 90 ms); the log transform makes both well behaved. This follows common practice in athlete HRV
monitoring (Plews et al., 2013).

For each night `t` with date `D`:

1. **Window.** The baseline nights are the measured nights with a date in `[D - windowDays,
   D - 1]`. Tonight is never part of its own baseline, so an unusual night cannot hide itself.
   `baselineNightCount` is their number.
2. **Baseline.** If `baselineNightCount >= minBaselineNights`, the baseline is established:
   - `mean` = arithmetic mean of `ln(rmssd)` over the baseline nights
   - `sd` = sample standard deviation (divisor `count - 1`) of the same values
   - `typicalMillis = exp(mean)`, `lowerMillis = exp(mean - k * sd)`,
     `upperMillis = exp(mean + k * sd)`, where `k = normalRangeWidthSd`
3. **Status**, in this order:
   1. `NO_MEASUREMENT` if tonight has no RMSSD.
   2. `BASELINE_LEARNING` if the baseline is not established.
   3. Otherwise compare `x = ln(rmssd)`: `BELOW_NORMAL` if `x < mean - k * sd`, `ABOVE_NORMAL` if
      `x > mean + k * sd`, else `WITHIN_NORMAL`.
4. **Deviation.** `relativeDeviation = rmssd / typicalMillis - 1` when tonight is measured and
   the baseline is established.

### Numerical reproducibility

Counts must match exactly. Logarithms and exponentials may differ in the last bit between math
libraries, and summation order may differ, so golden tests compare `typicalMillis`,
`lowerMillis`, `upperMillis` and `relativeDeviation` with a relative tolerance of `1e-9`. Statuses
must match exactly; to keep that possible, the golden test generator refuses any case where
`ln(rmssd)` lies within `1e-9` of a range boundary.

## Worked example

With `minBaselineNights = 4` and the other defaults, nights on 1–4 March measured 50, 40, 45 and
60 ms:

- ln values: 3.912, 3.689, 3.807, 4.094; `mean = 3.8755`, `sd = 0.1720`
- `typicalMillis = 48.21`, normal range `40.59 – 57.26` ms

| Tonight (5 March) | Status          | relativeDeviation |
| ----------------- | --------------- | ----------------- |
| 48 ms             | `WITHIN_NORMAL` | -0.004            |
| 35 ms             | `BELOW_NORMAL`  | -0.274            |
| not measured      | `NO_MEASUREMENT` | absent           |

On 1–4 March themselves the status is `BASELINE_LEARNING`, with `baselineNightCount` 0, 1, 2 and
3: the caller can show "learning your baseline, 3 of 4 nights" instead of a misleading number.

## Known limitations and future work

- **Cold start.** A new user sees no comparison for the first week. A later version can start
  from a population prior and shift towards the personal baseline as nights accumulate.
- A nearly constant history gives a very narrow range, so small changes are flagged. A minimum
  range width is a candidate refinement once real data is available.
- Illness, travel or alcohol inside the window shift the baseline itself; robust statistics
  (median, trimmed mean) are an alternative worth evaluating.

## References

- Plews, D. J., Laursen, P. B., Stanley, J., Kilding, A. E., and Buchheit, M. (2013). Training
  adaptation and heart rate variability in elite endurance athletes: opening the door to effective
  monitoring. *Sports Medicine*, 43(9), 773–781.
- Shaffer, F., and Ginsberg, J. P. (2017). An overview of heart rate variability metrics and
  norms. *Frontiers in Public Health*, 5, 258.
