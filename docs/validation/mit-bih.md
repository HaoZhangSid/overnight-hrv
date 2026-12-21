# Validation: artifact detection and RMSSD on the MIT-BIH Arrhythmia Database

- Data: MIT-BIH Arrhythmia Database v1.0.0, reference beat annotations only
- Code: [`overnight_hrv.validation.mitbih`](../../reference/src/overnight_hrv/validation/mitbih.py)
- Raw output: [`mit-bih-results/results.csv`](mit-bih-results/results.csv) (one row per record)
  and [`mit-bih-results/summary.json`](mit-bih-results/summary.json)

> This is an engineering check of an algorithm against public reference labels, **not a clinical
> validation**. The records are about 30 minutes long, not overnight, and the database was
> deliberately chosen to be rich in arrhythmias: it is far harder than the sleep of a typical
> healthy wearable user.

## Purpose

[Artifact detection](../spec/artifact-detection.md) labels each RR interval as `NORMAL` or as an
artifact, and [RMSSD](../spec/overnight-rmssd.md) uses only pairs of adjacent `NORMAL` intervals.
Until now both were only tested on synthetic data. This check asks two questions on real,
expert-annotated heartbeats:

1. How well does the detector separate the intervals that a cardiologist would exclude from HRV
   from the clean normal-to-normal (NN) intervals?
2. How much RMSSD error is left after the detector, compared with no filtering at all?

## Data and licence

The MIT-BIH Arrhythmia Database contains 48 half-hour two-channel ECG recordings from 47 subjects,
sampled at 360 Hz, in which two or more cardiologists annotated every beat (Moody and Mark, 2001).
It is distributed by PhysioNet (Goldberger et al., 2000) under the
[Open Data Commons Attribution License v1.0](https://opendatacommons.org/licenses/by/1-0/), as
stated on the database's PhysioNet page. Only the annotation (`.atr`) and header (`.hea`) files
were used; no ECG signal was read. The data is not part of this repository.

The detector never sees the annotations' beat types: it only gets the RR intervals derived from
the annotated beat times. In a wearable the beat times would come from an optical or ECG sensor
and would contain detection errors that MIT-BIH annotations do not have; see
[Limitations](#limitations).

## Method

1. **Beats.** Annotations with the beat symbols `N L R B A a J S V r F e j n E / f Q ?` are beats;
   all others (`+` rhythm change, `~` noise, `|` isolated artifact, `x` non-conducted P wave,
   `"` comment, `!` ventricular flutter wave, `[` `]` flutter start and end) are skipped.
2. **RR intervals.** Interval `i` is the time from beat `i` to beat `i + 1`.
3. **Reference label.** An interval is **clean NN** when both of its beats are in the AAMI N
   class `{N, L, R, e, j}` (normal, left or right bundle branch block, atrial or nodal escape
   beat). This is the standard NN definition. Every other interval is a reference positive: it
   should be excluded from HRV. This is the **primary reference**.

   A **strict reference** also drops clean NN intervals that no HRV analyst would use: those with a
   non-beat annotation strictly inside them from `! | x [ ]` (ventricular flutter wave, isolated
   QRS-like artifact, non-conducted P wave, flutter start and end), and those longer than
   2000 ms. As a sensitivity analysis, intervals that contain a `~` (change in signal quality)
   marker are also dropped. This removes only the intervals at the marker, not whole noisy
   stretches, so it is a rough check, not a third reference.
4. **Detector.** `detect_artifacts` with the spec defaults (range 300–2000 ms, local median of up
   to 5 neighbours on each side, 20 % threshold). "Not `NORMAL`" counts as a positive.
5. **Detection metrics** against the primary reference, per record and pooled over the intervals
   of all records in a group (micro-pooled: every interval counts once, so records with many
   ectopic beats weigh more). The median of the per-record values (macro) is given for comparison:
   sensitivity (share of reference positives flagged), specificity (share of clean NN intervals
   not flagged) and positive predictive value (PPV, share of flagged intervals that are reference
   positives). Sensitivity is also broken down by the AAMI class of the non-N beat bounding the
   interval: S (supraventricular ectopic: `A a J S n`), V (ventricular ectopic: `V E r`),
   F (fusion: `F`) and Q (paced or unclassifiable: `/ f Q ? B`). An interval between an S and a V
   beat counts in both.
6. **RMSSD,** three ways, all over adjacent pairs:
   - **true:** pairs where both intervals are clean NN (also computed with the strict reference);
   - **raw:** all pairs, no filtering;
   - **detector:** `calculate_rmssd` on the detector's labels. With its quality gates
     (at least 250 valid pairs and a normal ratio of at least 0.8) the value may be withheld,
     which is a result, not a failure. The tables also report the value with the gates turned off
     (`min_valid_pairs = 1`, `min_normal_ratio = 0`), so that every record has a number.

   Relative error is `(estimate − true) / true`. Across records the median and interquartile range
   (IQR, 25th to 75th percentile, NumPy's default linear interpolation) of the absolute relative
   error are reported.
7. **Groups.**
   - **Excluded:** the paced records 102, 104, 107 and 217. Most of their beats are paced (`/`),
     so there are few NN intervals and HRV is not meaningful.
   - **Atrial fibrillation (AF):** records with any `(AFIB` rhythm annotation: 201, 202, 203, 210,
     219, 221 and 222: 7 records from 6 subjects, as 201 and 202 come from the same person (217
     also has AF but is paced). In AF, beats are conducted normally and
     annotated `N`, yet the intervals are chaotic. A beat-to-beat artifact filter is not designed
     for AF, so these records are reported separately.
   - **Main:** the other 37 records.

## Results

All numbers below are copied from `results.csv` and `summary.json` of one run of the command
under [How to reproduce](#how-to-reproduce), rounded for display.

### Detection, pooled over all intervals (primary reference)

| Group | Records | TP | FP | FN | TN | Sensitivity | Specificity | PPV |
| ----- | ------: | -: | -: | -: | -: | ----------: | ----------: | --: |
| Main  | 37 | 8759 | 495 | 6176 | 68473 | 58.6 % | 99.3 % | 94.7 % |
| AF    | 7  | 2398 | 3706 | 866 | 9816 | 73.5 % | 72.6 % | 39.3 % |

TP: flagged and not clean NN. FP: flagged but clean NN. FN: not flagged but not clean NN.
TN: not flagged and clean NN. Median per-record sensitivity in the main group: 54.5 % over the 34
records that have any reference positive, 64.0 % over the 26 records with at least 10.

### Sensitivity by kind of beat (main group)

| Class of the non-N beat             | Intervals | Sensitivity |
| ----------------------------------- | --------: | ----------: |
| V, ventricular ectopic              | 10556 | 75.3 % |
| S, supraventricular ectopic         | 3129  | 25.8 % |
| F, fusion of ventricular and normal | 1569  | 14.9 % |
| Q, paced or unclassifiable          | 21    | 33.3 % |

### RMSSD error across records

Median absolute relative error, with the IQR in brackets. "Gates on" counts only the records whose
value was returned; "gates off, same records" uses the same records with the gates turned off.

| Group, reference | Raw (no filtering) | Detector, gates off | Detector, gates off, same records | Detector, gates on |
| ---------------- | ------------------ | ------------------- | --------------------------------- | ------------------ |
| Main, primary | 101.3 % (9.6–366.6 %), n = 37 | 10.7 % (2.6–32.2 %), n = 37 | 10.2 % (2.3–27.5 %), n = 28 | 10.2 % (2.3–27.5 %), n = 28 |
| Main, strict  | 128.4 % (8.7–386.0 %), n = 36 | 9.6 % (2.1–29.7 %), n = 36 | 9.6 % (2.1–25.9 %), n = 28 | 9.6 % (2.1–25.9 %), n = 28 |
| AF, primary   | 44.5 % (25.3–50.4 %), n = 7 | 60.6 % (51.5–62.0 %), n = 7 | — | all 7 withheld |
| AF, strict    | 47.8 % (38.2–54.4 %), n = 7 | 49.3 % (44.4–61.2 %), n = 7 | — | all 7 withheld |

- In the main group 9 records were withheld, all with status `TOO_MANY_ARTIFACTS` (none with
  `TOO_FEW_VALID_PAIRS`), and 28 returned a value.
- With the strict reference, record 232 has no adjacent pair of clean intervals left, so its strict
  RMSSD is undefined; hence n = 36.
- Median signed relative error, main group: primary reference raw +101.3 %, detector with gates off
  +0.7 %, with gates on +0.0 %; strict reference raw +128.4 %, gates off +1.9 %, gates on +1.1 %.
  In the AF group the detector with gates off underestimates: −60.6 % (primary), −49.3 % (strict).
- Sensitivity analysis, main group, detector with gates off: with `~` markers also excluded from the
  strict reference, the median absolute error is 8.0 % (1.9–27.4 %), n = 36. The biggest changes:
  record 105 goes from −49.8 % to +0.7 % and record 101 from −11.2 % to +2.0 %.

### Per record, main group

RMSSD values in milliseconds. "True" uses the primary reference, "Strict" the strict one. "Detector"
is the value with the gates off; the gate column says whether the gated value was returned, with the
normal ratio. Errors are signed. "Positives" is the number of reference positives (TP + FN);
sensitivity is shown only when there are at least 10. A dash means "not defined" or "not shown".

| Record | Intervals | Positives | Sens. % | Spec. % | PPV % | True | Strict | Raw | Detector | Gate (normal ratio) | Raw err. % | Det. err. % | Det. err. vs strict % |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 100 | 2272 | 68 | 73.5 | 100.0 | 100.0 | 27.5 | 27.5 | 63.2 | 30.4 | OK (0.978) | +130.1 | +10.7 | +10.7 |
| 101 | 1864 | 10 | 40.0 | 99.9 | 80.0 | 43.4 | 43.4 | 55.0 | 38.5 | OK (0.997) | +26.8 | -11.2 | -11.2 |
| 103 | 2083 | 4 | — | 100.0 | 100.0 | 31.5 | 31.5 | 33.4 | 32.0 | OK (0.999) | +5.8 | +1.5 | +1.5 |
| 105 | 2571 | 92 | 90.2 | 99.9 | 96.5 | 41.4 | 41.8 | 94.8 | 21.0 | OK (0.967) | +128.8 | -49.4 | -49.8 |
| 106 | 2026 | 943 | 95.3 | 95.6 | 94.9 | 54.8 | 54.8 | 434.9 | 54.9 | withheld (0.533) | +694.0 | +0.3 | +0.3 |
| 108 | 1762 | 44 | 95.5 | 97.4 | 48.8 | 88.3 | 88.3 | 146.6 | 64.5 | OK (0.951) | +66.0 | -27.0 | -26.9 |
| 109 | 2531 | 80 | 33.8 | 100.0 | 100.0 | 24.8 | 24.8 | 45.0 | 32.7 | OK (0.989) | +81.5 | +32.2 | +32.2 |
| 111 | 2123 | 2 | — | 100.0 | 50.0 | 35.8 | 35.8 | 36.5 | 34.4 | OK (0.999) | +2.2 | -3.8 | -3.8 |
| 112 | 2538 | 4 | — | 100.0 | 100.0 | 17.0 | 17.0 | 20.1 | 17.5 | OK (0.999) | +18.0 | +2.6 | +2.6 |
| 113 | 1794 | 12 | 50.0 | 97.5 | 11.8 | 93.9 | 93.9 | 102.8 | 84.8 | OK (0.972) | +9.6 | -9.7 | -9.7 |
| 114 | 1878 | 110 | 69.1 | 100.0 | 100.0 | 47.6 | 47.6 | 157.1 | 53.0 | OK (0.960) | +229.9 | +11.2 | +11.2 |
| 115 | 1952 | 0 | — | 98.8 | 0.0 | 74.1 | 74.0 | 74.1 | 67.0 | OK (0.988) | +0.0 | -9.6 | -9.4 |
| 116 | 2411 | 218 | 99.1 | 100.0 | 100.0 | 18.2 | 18.2 | 129.8 | 18.2 | OK (0.910) | +613.4 | +0.0 | +0.0 |
| 117 | 1534 | 2 | — | 100.0 | 100.0 | 34.7 | 34.7 | 36.8 | 34.7 | OK (0.999) | +6.1 | +0.0 | +0.0 |
| 118 | 2277 | 221 | 48.9 | 99.6 | 92.3 | 65.1 | 20.5 | 111.4 | 35.7 | OK (0.949) | +71.2 | -45.2 | +73.7 |
| 119 | 1986 | 888 | 99.8 | 99.1 | 98.9 | 34.5 | 34.5 | 466.4 | 34.7 | withheld (0.549) | +1253.0 | +0.7 | +0.7 |
| 121 | 1862 | 4 | — | 100.0 | 100.0 | 20.1 | 20.1 | 37.5 | 20.1 | OK (0.998) | +86.4 | +0.0 | +0.0 |
| 122 | 2475 | 0 | — | 100.0 | — | 19.1 | 19.1 | 19.1 | 19.1 | OK (1.000) | +0.0 | +0.0 | +0.0 |
| 123 | 1517 | 6 | — | 98.0 | 16.7 | 102.5 | 102.5 | 107.1 | 93.5 | OK (0.976) | +4.5 | -8.7 | -8.7 |
| 124 | 1618 | 104 | 30.8 | 100.0 | 100.0 | 41.8 | 41.8 | 96.8 | 43.5 | OK (0.980) | +131.6 | +4.2 | +4.2 |
| 200 | 2600 | 1655 | 74.1 | 97.5 | 98.1 | 56.6 | 56.6 | 264.1 | 74.4 | withheld (0.519) | +366.6 | +31.4 | +31.4 |
| 205 | 2655 | 126 | 63.5 | 99.9 | 97.6 | 15.3 | 15.3 | 71.4 | 17.3 | OK (0.969) | +367.4 | +13.5 | +13.4 |
| 207 | 1859 | 416 | 48.1 | 99.4 | 95.7 | 269.3 | 32.2 | 3303.7 | 32.9 | OK (0.888) | +1126.7 | -87.8 | +2.3 |
| 208 | 2954 | 2260 | 42.3 | 98.1 | 98.7 | 23.8 | 23.7 | 214.8 | 72.2 | withheld (0.672) | +801.8 | +203.3 | +204.8 |
| 209 | 3004 | 516 | 25.0 | 99.7 | 94.9 | 31.7 | 31.6 | 63.8 | 39.7 | OK (0.955) | +101.3 | +25.2 | +25.6 |
| 212 | 2747 | 0 | — | 99.7 | 0.0 | 26.2 | 26.2 | 26.2 | 25.9 | OK (0.997) | +0.0 | -1.2 | -1.2 |
| 213 | 3250 | 1199 | 4.5 | 100.0 | 98.2 | 19.9 | 19.9 | 48.6 | 34.2 | OK (0.983) | +144.0 | +71.8 | +71.8 |
| 214 | 2261 | 503 | 98.2 | 99.9 | 99.6 | 41.6 | 41.6 | 288.0 | 43.9 | withheld (0.781) | +591.5 | +5.4 | +5.4 |
| 215 | 3362 | 312 | 64.4 | 99.7 | 96.2 | 25.8 | 25.8 | 78.1 | 29.5 | OK (0.938) | +202.8 | +14.3 | +14.3 |
| 220 | 2047 | 154 | 59.1 | 99.5 | 90.1 | 24.9 | 24.9 | 100.7 | 32.2 | OK (0.951) | +303.8 | +29.2 | +29.2 |
| 223 | 2604 | 908 | 65.3 | 99.8 | 99.5 | 23.3 | 23.3 | 177.6 | 44.6 | withheld (0.771) | +662.0 | +91.4 | +91.4 |
| 228 | 2052 | 729 | 94.8 | 96.7 | 94.1 | 72.3 | 72.2 | 330.0 | 66.8 | withheld (0.642) | +356.5 | -7.6 | -7.6 |
| 230 | 2255 | 2 | — | 100.0 | — | 28.4 | 28.4 | 28.6 | 28.6 | OK (1.000) | +0.7 | +0.7 | +0.7 |
| 231 | 1570 | 5 | — | 98.4 | 7.4 | 115.1 | 115.1 | 117.2 | 56.6 | OK (0.983) | +1.8 | -50.9 | -50.9 |
| 232 | 1779 | 1657 | 17.1 | 0.8 | 70.0 | 1422.9 | — | 849.9 | 33.0 | withheld (0.773) | -40.3 | -97.7 | — |
| 233 | 3078 | 1624 | 80.3 | 99.8 | 99.8 | 15.4 | 15.4 | 222.3 | 56.1 | withheld (0.575) | +1347.4 | +265.5 | +265.5 |
| 234 | 2752 | 57 | 14.0 | 100.0 | 100.0 | 17.5 | 17.5 | 27.5 | 18.3 | OK (0.997) | +57.3 | +4.8 | +4.8 |

### Per record, atrial fibrillation group

| Record | Intervals | Positives | Sens. % | Spec. % | PPV % | True | Strict | Raw | Detector | Gate (normal ratio) | Raw err. % | Det. err. % | Det. err. vs strict % |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 201 | 1962 | 620 | 58.5 | 71.5 | 48.7 | 264.6 | 205.3 | 382.4 | 122.6 | withheld (0.620) | +44.5 | -53.6 | -40.2 |
| 202 | 2135 | 132 | 78.0 | 83.6 | 23.9 | 135.2 | 135.4 | 208.2 | 53.3 | withheld (0.798) | +54.0 | -60.6 | -60.6 |
| 203 | 2979 | 778 | 76.0 | 45.8 | 33.1 | 221.3 | 221.0 | 267.8 | 83.9 | withheld (0.401) | +21.0 | -62.1 | -62.0 |
| 210 | 2649 | 422 | 64.0 | 88.1 | 50.5 | 119.5 | 119.5 | 175.4 | 81.3 | withheld (0.798) | +46.8 | -32.0 | -32.0 |
| 219 | 2153 | 144 | 56.9 | 70.1 | 12.0 | 284.8 | 196.1 | 289.8 | 101.0 | withheld (0.683) | +1.8 | -64.5 | -48.5 |
| 221 | 2426 | 785 | 85.5 | 75.9 | 62.9 | 224.4 | 224.4 | 290.9 | 85.6 | withheld (0.560) | +29.6 | -61.8 | -61.8 |
| 222 | 2482 | 383 | 83.0 | 74.2 | 37.0 | 157.7 | 157.7 | 244.6 | 79.9 | withheld (0.654) | +55.0 | -49.3 | -49.3 |

## What the results mean

- **The quality gate does not catch the detector's misses, and does not improve accuracy.** Of the
  28 main-group values the gates returned, 9 are more than 25 % off the primary reference:
  105 (−49 %), 108 (−27 %), 109 (+32 %), 118 (−45 %), 207 (−88 %), 209 (+25 %), 213 (+72 %),
  220 (+29 %) and 231 (−51 %). All of them had a normal ratio of at least 0.888, well above the
  0.80 limit. Against the strict reference it is 8 of 28 (207 drops out at +2 %; 118 becomes
  +74 %). Worked example, record 213: it has 1199 intervals touching a non-N beat, mostly fusion
  beats and ventricular ectopic beats close to the normal rhythm. The detector flagged 54 of them
  (4.5 %), so it labelled 98.3 % of all intervals `NORMAL`, the gate let the value through, and
  the RMSSD was 34.2 ms against a true 19.9 ms: 72 % too high. The gate only sees the detector's
  own labels, so intervals the detector misses are invisible to it. The gates also only withhold:
  on the same 28 records the detector's error without gates is the same 10.2 % (9.6 % strict), so
  the drop from 10.7 % to 10.2 % comes from which records are counted, not from better values.
  A [proposal](../spec/proposals/quality-signal.md) evaluates quality signals that look at the RR
  data instead of the labels.
- **The detector removes most of the RMSSD error.** Without filtering, the median record's RMSSD
  is about twice the true value; after the detector the median absolute error is about 10 % with
  either reference, and the median signed error is close to zero. Ectopic beats are the main
  reason: a single premature beat creates one short and one long interval, whose differences
  dominate RMSSD.
- **When it flags, it is usually right; it misses a lot.** In the main group, specificity is
  99.3 % and PPV 94.7 %, but sensitivity is only 58.6 %. The detector can only flag an interval
  that differs from its local median by more than 20 % (or is out of range), so by construction
  it misses ectopic beats that shift the timing less than that. That is what happens with
  supraventricular ectopic beats (25.8 % flagged) and fusion beats (14.9 %), against 75.3 % for
  ventricular ectopic beats.
- **The gate withholds the hardest records.** The 9 withheld main-group records (frequent ectopic
  beats or pauses: 106, 119, 200, 208, 214, 223, 228, 232, 233) had normal ratios between 0.519
  and 0.781. Of them, 208, 223 and 233 would have been 91–266 % too high.
- **AF is out of scope, and the gate handles it.** In AF the detector flags many genuinely
  irregular intervals (specificity 72.6 %) and the remaining ones underestimate the "true" RMSSD by
  about 50–60 %. All 7 AF records were withheld. Two of them (202 and 210) were withheld by a hair,
  with a normal ratio of 0.798 against the 0.80 limit.
- **The choice of reference matters for single records, not for the median.** The strict reference
  changes the true RMSSD of 207 from 269.3 to 32.2 ms (detector error −87.8 % → +2.3 %) and of 118
  from 65.1 to 20.5 ms (−45.2 % → +73.7 %; the pauses after non-conducted P waves had inflated the
  primary value). This resolves the question of 207: with the primary reference its −88 % is in
  the headline numbers, with the strict one it is not, and both are reported. The median error
  moves only from 10.7 % to 9.6 %.

## Limitations

- **Not overnight, not healthy, not wearable data.** Records are about 30 minutes of mostly
  daytime ambulatory ECG from patients chosen for their arrhythmias. Healthy sleep has far fewer
  ectopic beats, so detection is harder here, but the gates (250 pairs, ratio 0.8) were designed
  for whole nights.
- **No sensor errors.** Beat times come from expert annotations of a clean ECG. A wearable's
  missed and extra beats, which the detector was mainly designed for, are not tested here. A next
  step is to inject synthetic missed and extra beats into these RR series, or to use a database
  of wearable recordings.
- **The reference label is not perfect for HRV.** "Both beats N class" counts some intervals as
  clean NN that no HRV analyst would use:
  - Record 207 has a 14.7 s "clean NN" interval across a ventricular flutter episode: the flutter
    waves (`!`) are not beats, so the interval spans the whole episode. The five largest
    successive differences make up 99 % of the sum of squares behind its true RMSSD (269 ms), so
    its −87.8 % detector error says more about the reference than about the detector.
  - Record 232 has only 122 clean NN intervals, 34 of them over 2 s (up to 4.2 s, long sinus
    pauses). Its true RMSSD of 1423 ms is not a meaningful HRV value; the detector flags the
    pauses as out of range, which gives the 0.8 % specificity.
  - Escape beats (`e`, `j`) are in the AAMI N class, so the long pause before an escape beat is a
    clean NN interval.

  The strict reference removes the first two cases (see [Method](#method)), not the third.
- **Non-sinus rhythms in the main group.** Only AF is separated. The rhythm annotations of the
  main group also contain second-degree AV block (231), idioventricular rhythm (124, 207), nodal
  rhythm (124), ventricular flutter (207), ventricular tachycardia (106, 200, 205, 207, 213, 214,
  215, 223, 233), supraventricular tachyarrhythmia (114, 207, 209, 220, 234), pre-excitation (230),
  sinus bradycardia (232), and ventricular bigeminy and trigeminy (106, 119, 124, 200, 207, 208,
  213, 214, 223, 228, 233). In 231, for example, the 2:1 block periods double the NN interval;
  both references count those as clean, and the detector's −51 % there is a disagreement about
  physiology rather than an artifact error.
- **Record-level AF grouping.** A record is in the AF group if it contains any AF episode, even a
  short one; its other rhythms are also counted there.
- **One RMSSD per record.** The library's RMSSD is one value per night, so each record gives one
  value; 37 values are enough for a median and IQR, not for fine-grained claims.

## How to reproduce

Download the `RECORDS` file and the `.atr` and `.hea` file of every record from
[the database's PhysioNet page](https://physionet.org/content/mitdb/1.0.0/) into a folder, and
check them against the `SHA256SUMS.txt` published there. Then, from the repository root:

```sh
cd reference
pip install -e ".[validation]" -c constraints.txt
python -m overnight_hrv.validation.mitbih --data-dir <folder with the MIT-BIH files> --out ../docs/validation/mit-bih-results
```

Instead of `--data-dir`, the environment variable `MITDB_DIR` may hold the folder. With it set,
`pytest` also runs a regression check of record 100 against the real files. The run takes a
few seconds and is deterministic. It used Python 3.11, NumPy 2.1.3 and wfdb 6.3.0.

## References

- Moody, G. B., and Mark, R. G. (2001). The impact of the MIT-BIH Arrhythmia Database. *IEEE
  Engineering in Medicine and Biology Magazine*, 20(3), 45–50.
- Goldberger, A. L., Amaral, L. A. N., Glass, L., Hausdorff, J. M., Ivanov, P. C., Mark, R. G.,
  Mietus, J. E., Moody, G. B., Peng, C.-K., and Stanley, H. E. (2000). PhysioBank, PhysioToolkit,
  and PhysioNet: components of a new research resource for complex physiologic signals.
  *Circulation*, 101(23), e215–e220.
- ANSI/AAMI EC57:2012 (R2020). Testing and reporting performance results of cardiac rhythm and ST
  segment measurement algorithms. Association for the Advancement of Medical Instrumentation (beat
  classes N, S, V, F, Q).
