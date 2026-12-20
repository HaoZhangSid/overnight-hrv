# Proposal: a quality signal that does not trust the detector's labels

- Status: **proposal, not part of the spec**. Nothing in `rmssd.py` or the Java library uses it.
- Prototype: [`overnight_hrv.quality`](../../../reference/src/overnight_hrv/quality.py);
  evaluation in the MIT-BIH harness
  ([`validation/mitbih.py`](../../../reference/src/overnight_hrv/validation/mitbih.py),
  [`validation/thresholds.py`](../../../reference/src/overnight_hrv/validation/thresholds.py)).
- Numbers: copied from `quality_signals` in
  [`summary.json`](../../validation/mit-bih-results/summary.json) and the `quality_*` columns of
  [`results.csv`](../../validation/mit-bih-results/results.csv), one run of the command in the
  [MIT-BIH report](../../validation/mit-bih.md#how-to-reproduce). If the installed
  `overnight_hrv` package points at another checkout (for example in a git worktree), run it with
  `PYTHONPATH=src` from `reference/`.
- **Verdict: worth testing on independent data, not ready to adopt.** The thresholds fixed in
  advance caught nothing. A threshold tuned with leave-one-record-out on the agreement ratio
  catches 4 of the 9 bad values without withholding a good one, but on 28 values from a database
  that is not overnight sleep, and clean but non-stationary nights may push it over the same
  threshold (see [Limitations](#limitations)).

## Problem

The RMSSD gates (`minValidPairs`, `minNormalRatio`) look only at the detector's own labels. An
artifact the detector misses is labelled `NORMAL`, so it is invisible to them. On MIT-BIH, 9 of the
28 values the gates returned in the main group are more than 25 % off the reference, all with a
normal ratio of at least 0.888 (record 213: ratio 0.983, +72 %). A signal is needed that looks at
the RR data itself, so that it can notice what the detector did not.

## Pre-registered evaluation plan

Kept as committed before the evaluation (commit `752dc82`), apart from this paragraph. The only
evidence of the order is local git history: the commits are minutes apart and nothing was pushed
before the analysis, so this is the author's statement, with no external timestamp. Not
pre-registered: the tie-break rule and the one-sided direction (value above threshold) of the
leave-one-record-out step, and the choice of C1 among the three candidates (see
[Chosen candidate](#chosen-candidate-c1-agreement-ratio)).

Written down before computing any of the candidates below on the MIT-BIH records. What was already
known at this point: the per-record errors in the [MIT-BIH report](../../validation/mit-bih.md),
so which records are badly off. Not known: the value of any candidate on any record.

Notation: `d_raw` are all successive differences of the raw RR series (no labels used),
`d_nn` the differences the RMSSD uses (both intervals `NORMAL`), `MAD(x) = median(|x − median(x)|)`
and `S(x) = 1.4826 · MAD(x)`, a robust estimate of the standard deviation (equal to it for normally
distributed data).

| Candidate | Definition | Uses labels? | Fixed rule, chosen in advance |
| --- | --- | --- | --- |
| C1 agreement | `A = RMSSD / S(d_raw)` | only through the RMSSD it checks | flag if `A > 2` or `A < 0.5` |
| C2 tail weight | `T = RMSSD / S(d_nn)` | yes, which pairs are kept | flag if `T > 2` |
| C3 irregularity | `I = S(d_raw) / median(rr)` | no | flag if `I > 0.10` |

Reasoning for the fixed rules: for normally distributed differences with mean near zero, RMSSD and
`S` estimate the same number, so `A` and `T` are near 1; real beat-to-beat differences have heavier
tails, so a factor of 2 either way is a generous band. Missed ectopic beats add a few very large
differences, which raise the RMSSD much more than the median-based `S`. For `I`, sinus rhythm at
rest has RMSSD of a few percent of the RR interval; atrial fibrillation (AF) is far more
irregular. The 0.10 is a round number from that reasoning, not from data.

Outcome on the main group: of the 28 values the current gates return, how many of the 9 that are
more than 25 % off (primary reference) a candidate flags, and how many of the 19 good ones it
wrongly flags; plus the AF group. Second, as an overfitting check, leave-one-record-out (LORO):
for each main-group record, the threshold that maximises (bad flagged − good flagged) on the other
returned records is applied to the held-out record.

## Results

"Bad" means more than 25 % off the reference, as in the MIT-BIH report. The 28 returned values of
the main group are 9 bad and 19 good with the primary reference, 8 and 20 with the strict one.

### Signal values

| Signal | Good returned values (n = 19) | Bad returned values | Withheld, main (n = 9) | AF (n = 7) |
| --- | --- | --- | --- | --- |
| C1 agreement `A` | 0.88–1.19 | 0.98–1.61 | 0.07–1.08 | 0.32–0.72 |
| C2 tail weight `T` | 0.88–1.19 | 0.98–1.73 | 1.03–2.73 | 0.94–1.18 |
| C3 irregularity `I` | 0.020–0.089 | 0.027–0.064 | 0.059–0.547 | 0.083–0.424 |

Bad values, primary reference (error of the returned RMSSD, then `A`, `T`, `I`):

| Record | Error | `A` | `T` | `I` |
| ---: | ---: | ---: | ---: | ---: |
| 105 | −49 % | 1.02 | 1.02 | 0.029 |
| 108 | −27 % | 0.98 | 1.12 | 0.064 |
| 109 | +32 % | 1.14 | 1.14 | 0.040 |
| 118 | −45 % (strict +74 %) | 1.44 | 1.73 | 0.030 |
| 207 | −88 % (strict +2 %) | 1.00 | 1.14 | 0.035 |
| 209 | +25 % | 1.61 | 1.61 | 0.039 |
| 213 | +72 % | 1.38 | 1.66 | 0.044 |
| 220 | +29 % | 1.30 | 1.30 | 0.027 |
| 231 | −51 % | 0.98 | 0.98 | 0.058 |

The highest `A` among good values is 1.19 (record 111), then 1.16 (230).

### Pre-registered limits: nothing caught

| Signal and limit | Bad flagged (primary) | Good flagged (primary) | Bad flagged (strict) | Good flagged (strict) | Withheld main flagged | AF flagged |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| C1 `A > 2` or `A < 0.5` | 0 of 9 | 0 of 19 | 0 of 8 | 0 of 20 | 6 of 9 | 3 of 7 |
| C2 `T > 2` | 0 of 9 | 0 of 19 | 0 of 8 | 0 of 20 | 1 of 9 | 0 of 7 |
| C3 `I > 0.10` | 0 of 9 | 0 of 19 | 0 of 8 | 0 of 20 | 6 of 9 | 6 of 7 |

The limits fixed in advance were too generous: the bad values have `A` and `T` up to 1.6–1.7, not
above 2. Withheld main: C1 and C3 flag 106, 119, 200, 208, 228 and 233; C2 flags only 233. AF: C1
flags 201, 203 and 221; C3 flags all but 202 (`I` = 0.083).

### Leave-one-record-out threshold

For each returned record, the threshold (rule: value above it) that maximises bad flagged minus
good flagged on the other 27 records is applied to it; ties go to fewer good flagged, then to the
higher threshold.

| Signal | Bad flagged (primary) | Good flagged (primary) | Bad flagged (strict) | Good flagged (strict) | Thresholds chosen |
| --- | ---: | ---: | ---: | ---: | --- |
| C1 agreement | 4 of 9: 118, 209, 213, 220 | 0 of 19 | 4 of 8: same | 0 of 20 | 1.23–1.29 |
| C2 tail weight | 3 of 9: 118, 209, 213 | 0 of 19 | 3 of 8: same | 0 of 20 | 1.25–1.40 |
| C3 irregularity | 0 of 9 | 0 of 19 | 0 of 8 | 0 of 20 | above every value |

### Before and after, main group, returned values only

With C1 and the limit 1.25 (`SUGGESTED_AGREEMENT_MAX`, taken from the leave-one-out range and so
found on this data), the four flagged records would be withheld as well. Numbers from
`agreement_at_suggested_limit` in `summary.json`.

| Reference | Bad values returned: before → after | Good values withheld | Largest remaining error |
| --- | --- | ---: | --- |
| Primary | 9 of 28 → 5 of 24 | 0 of 19 | 87.8 % (207) |
| Strict  | 8 of 28 → 4 of 24 | 0 of 20 | 50.9 % (231) |

For completeness, the median absolute relative error (IQR in brackets) goes from 10.2 %
(2.3–27.5 %) to 9.2 % (1.5–13.7 %) with the primary reference and from 9.6 % (2.1–25.9 %) to
6.8 % (1.5–11.8 %) with the strict one. This is not an independent improvement: n changes from 28
to 24 by removing large errors, so the median and upper quartile must drop.

The AF group does not change: all 7 records are already withheld by the normal-ratio gate, and the
"after" column only adds a withholding reason. Record 202, withheld with a normal ratio of 0.798,
is not flagged by any candidate at its chosen threshold.

## What the results mean

- **Pre-registered: a negative result.** None of the three signals, at the limits chosen in
  advance, flags a single returned value.
- **C1 separates the overestimates, not the underestimates.** With the strict reference, the
  four caught records are four of the five bad values that are too high (109, 118, 209, 213, 220).
  With the primary reference, 209, 213 and 220 are three of the four too-high values, and 118 is
  caught although its primary error is −45 %: its RMSSD is too high against the strict reference,
  which is what `A` reacts to. That is what the signal was designed for: missed ectopic beats
  inflate the RMSSD but barely move the median of the raw differences. The one too-high value it
  misses, 109 (+32 %, `A` = 1.14), lies among the good values.
- **The underestimates are out of reach by design.** 105, 108, 207 and 231 are too low because the
  detector removed real large differences or because the reference itself counts pauses as clean
  NN intervals (207's ventricular flutter gap, 231's 2:1 AV block; see the MIT-BIH report). Their
  `A` is 0.98–1.02, the same as clean records. No check on the kept data can tell that something
  real was thrown away.
- **The margin is thin.** The lowest caught value (220, 1.30) is only 9 % above the highest good
  value (111, 1.19). One more record in either direction could move the threshold.
- **C3 is a label-free sign of irregular rhythm, not of missed artifacts.** It flags 6 of 7 AF
  records and the 6 main records withheld for heavy ectopy, and no returned value. It could give
  the AF records a second, independent reason to be withheld (210 had a normal ratio of 0.798 but
  `I` = 0.186), but on MIT-BIH it changes no outcome.
- **C2 is not clearly different from C1.** It catches one record fewer (220), a difference of a
  single record. On many records `A` equals `T` (109, 111, 220, 230): when the detector removes
  almost nothing, the MAD of the kept differences is the MAD of all of them. C2 uses the detector's
  pairs, so it inherits some of their blindness.

## Chosen candidate: C1, agreement ratio

```
d_raw = rr[1:] − rr[:-1]               (all successive differences, no labels)
A     = RMSSD / (1.4826 · median(|d_raw − median(d_raw)|))
```

C1 was chosen after seeing the leave-one-record-out results of all three candidates; that choice
itself was not cross-validated.

Flag (or withhold) when `A` is above a threshold `A_max`. Undefined when the denominator is zero.
The data suggests `A_max` around 1.25, but that number comes from this data: it is a starting
point for the next dataset, not a parameter value. The lower side (`A` well below 1) marks records
where most differences are artifacts or irregular rhythm; the existing normal-ratio gate already
withholds all of those on MIT-BIH, so the proposal does not use it.

1.4826 is the factor that makes the median absolute deviation (MAD) a consistent estimate of the
standard deviation for normally distributed data (Rousseeuw and Croux, 1993). Using it to check
RMSSD against a robust estimate of the same spread is a heuristic of this project, not a published
method.

Cost: one median and one median of absolute deviations over a night of differences (about 30 000
values): a sort, or a selection algorithm, in Java.

## Limitations

- **Not overnight, not sleep, not wearable data.** MIT-BIH records are 30-minute ambulatory ECGs
  chosen for their arrhythmias; beat times come from expert annotations, with no sensor errors.
- **Small n.** 28 returned values, 9 bad. A difference of one record is 4 percentage points in any
  rate quoted here.
- **Chosen on the same data.** The pre-registered limits failed; the suggested threshold was then
  found on the same records. Leave-one-record-out reduces the optimism but does not remove it: the
  candidates themselves, the rule's direction and the 25 % cut-off were all picked knowing these
  records.
- **Records, not nights.** One value per record. A night with a short ectopic burst could look
  very different from a 30-minute record with ectopy throughout.
- **Non-stationary sleep can raise `A` without any artifact.** The overnight RMSSD is one value
  over a whole night, and sleep is not stationary: deep sleep, REM sleep and awakenings have
  different beat-to-beat variability. Mixing them makes the distribution of successive differences
  heavy-tailed, and the RMSSD, a quadratic mean, rises more than the median-based scale. Simulated
  clean differences (checked in `test_clean_but_heavy_tailed_differences_raise_the_agreement_ratio`
  in `reference/tests/test_quality.py`, n = 40 000): normal, `A` ≈ 1.00; two equal halves whose
  standard deviations differ 2×, `A` ≈ 1.16; 3×, `A` ≈ 1.40; Laplace-distributed differences,
  `A` ≈ 1.38. The last two are above 1.25 and would be flagged. Thirty-minute MIT-BIH records
  cannot show how often real nights look like this.
- **Timing resolution.** MIT-BIH is sampled at 360 Hz, so RR intervals and their differences are
  multiples of 2.78 ms. At low HRV the MAD of the differences is only a few such steps, so it is
  quantised and `A` is distorted. A wearable's optical (PPG) beat times have their own, different
  resolution and jitter.
- **"Bad" depends on the reference.** Record 118 is bad by −45 % or by +74 % depending on the
  reference; 207 is bad only with the primary one.

## What would be needed before adopting it

1. **A second, independent dataset**, ideally overnight and from healthy sleepers, with beat
   annotations or a trusted NN series (for example a PhysioNet sleep or normal-sinus-rhythm
   database), with `A_max` fixed before looking at it.
2. **Synthetic stress tests**: inject missed, extra and ectopic beats at known rates into clean
   series and check that `A` rises with the share of missed artifacts and stays near its clean
   value otherwise. In particular, clean but non-stationary series (calm and restless stretches,
   as in a real night) must not be flagged; the simulation above says that at 1.25 they would be.
   An alternative that may avoid this is to compute `A` per 5-minute window, where variability is
   closer to stationary, and to flag on, for example, the share of windows above the limit.
3. **A decision on the output**: withhold (a new status such as `INCONSISTENT_VARIABILITY`) or
   return the value with a flag. The current spec withholds rather than warns, so withholding is
   the consistent choice, but it costs nights.
4. **Spec and golden files** in both implementations, like every other parameter, only after 1–3.

## References

- Rousseeuw, P. J., and Croux, C. (1993). Alternatives to the median absolute deviation. *Journal
  of the American Statistical Association*, 88(424), 1273–1283.
