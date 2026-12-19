# Algorithm specification: overnight RMSSD

- Version: 1
- Status: implemented in `reference/` (Python) and `java/` (Java)

## Purpose

RMSSD (root mean square of successive differences) is the most widely used time-domain HRV
metric for recovery. It reflects short-term, beat-to-beat variation driven by the parasympathetic
("rest and digest") nervous system: higher values usually mean a more relaxed, better recovered
state. This step computes one RMSSD value for a night of RR intervals, using only the intervals
that [artifact detection](artifact-detection.md) labelled `NORMAL`, and reports whether the data
was good enough to trust the value.

## Input

- RR intervals in milliseconds, in recording order, for one sleep period.
- One status per interval from artifact detection.

## Output

| Field             | Meaning                                                                 |
| ----------------- | ----------------------------------------------------------------------- |
| `status`          | `OK`, `TOO_FEW_VALID_PAIRS` or `TOO_MANY_ARTIFACTS`                      |
| `rmssdMillis`     | The RMSSD in milliseconds when `status` is `OK`; absent otherwise       |
| `intervalCount`   | Number of input intervals                                               |
| `normalCount`     | Number of intervals labelled `NORMAL`                                   |
| `normalRatio`     | `normalCount / intervalCount`; defined as 0 when there are no intervals |
| `validPairCount`  | Number of successive differences used (see below)                       |

The value is withheld rather than returned with a warning when the data is not good enough: a
caller cannot accidentally display a number that should not be trusted.

## Parameters

| Name             | Default | Rationale                                                                  |
| ---------------- | ------- | -------------------------------------------------------------------------- |
| `minValidPairs`  | 250     | 5 minutes, the standard short-term HRV recording length, at 50 bpm          |
| `minNormalRatio` | 0.80    | With more than 1 in 5 intervals rejected, the sensor contact was poor       |

`minNormalRatio` is an engineering choice, not a published standard. It is a parameter so that it
can be tuned against real data.

## Algorithm

1. **Valid pairs.** For each `k` from `0` to `n - 2`, the successive difference
   `d = rr[k + 1] - rr[k]` is valid when both `rr[k]` and `rr[k + 1]` are `NORMAL`. A difference
   is never taken across an artifact: if `rr[k]` is an artifact, both the pair before it and the
   pair after it are skipped. This follows the Task Force definition of RMSSD over adjacent
   normal-to-normal (NN) intervals.
2. **Status**, checked in this order:
   1. `TOO_FEW_VALID_PAIRS` if `validPairCount < minValidPairs`. Checked first, because a ratio
      computed from very little data says nothing about sensor quality.
   2. `TOO_MANY_ARTIFACTS` if `normalRatio < minNormalRatio`.
   3. `OK` otherwise. Both limits are inclusive: exactly `minValidPairs` pairs, or a ratio of
      exactly `minNormalRatio`, is enough.
3. **RMSSD**, only when `OK`: `sqrt(sum(d * d for each valid d) / validPairCount)`.

### Numerical reproducibility

Statuses and counts must match exactly across implementations. The RMSSD value may differ in the
last bits, because implementations may sum the squared differences in a different order (NumPy
uses pairwise summation, a plain loop sums left to right). Golden tests therefore compare
`rmssdMillis` with a relative tolerance of `1e-12`, far below any physiologically meaningful
difference.

## Worked example

With `minValidPairs = 3` and `minNormalRatio = 0.80`, input
`[800, 850, 800, 1600, 850, 800, 850]`, where artifact detection marks only `1600`:

| k | rr[k] | rr[k+1] | Both normal | d   | d²   |
| - | ----- | ------- | ----------- | --- | ---- |
| 0 | 800   | 850     | yes         | 50  | 2500 |
| 1 | 850   | 800     | yes         | -50 | 2500 |
| 2 | 800   | 1600    | no          |     |      |
| 3 | 1600  | 850     | no          |     |      |
| 4 | 850   | 800     | yes         | -50 | 2500 |
| 5 | 800   | 850     | yes         | 50  | 2500 |

`validPairCount = 4`, `normalCount = 6`, `normalRatio = 6 / 7 ≈ 0.857`, status `OK`, and
`RMSSD = sqrt(10000 / 4) = 50 ms`. Without artifact detection the two pairs around `1600` would
contribute 800² and 750², and RMSSD would jump to about 450 ms, nine times the true value.

## Known limitations and future work

- One value for the whole night. Many devices instead average RMSSD over 5-minute windows, or
  over a specific sleep stage, which is less sensitive to slow trends; a windowed variant is a
  candidate for a later version.
- The input must already be restricted to the sleep period. Detecting sleep onset and wake-up is
  out of scope.

## References

- Task Force of the European Society of Cardiology and the North American Society of Pacing and
  Electrophysiology (1996). Heart rate variability: standards of measurement, physiological
  interpretation and clinical use. *Circulation*, 93(5), 1043–1065.
- Shaffer, F., and Ginsberg, J. P. (2017). An overview of heart rate variability metrics and
  norms. *Frontiers in Public Health*, 5, 258.
