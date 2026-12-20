# Proposal: a quality signal that does not trust the detector's labels

- Status: **proposal, not part of the spec**. Nothing in `rmssd.py` or the Java library uses it.
- Pre-registration written before any candidate was computed on MIT-BIH (see the commit history).

## Pre-registered evaluation plan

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
