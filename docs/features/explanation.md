# Feature: explain why a night's status changed

This file holds the brief, the decision log and, after release, the retrospective.

## Brief

### Problem

The personal baseline compares tonight with a range built from earlier nights. Both sides move, so
a status can change while tonight's value barely changed. Without a reason, a user reads "back to
normal" when the truth is "your normal range dropped". The library already has every number
needed to tell these cases apart; it just does not say which one happened.

### Who uses it and what they need

| User                              | Needs                                                               |
| --------------------------------- | ------------------------------------------------------------------- |
| App developer writing user text   | A small closed set of codes to map to translated sentences          |
| Backend developer storing results | A stable typed field that can be stored and versioned               |
| Data scientist checking results   | A rule they can recompute in Python and that matches exactly        |
| Firmware developer (later)        | No text, no allocation per night, fixed-size output                 |

### Acceptance criteria

1. Every assessment has exactly one reason from the closed set in the spec.
2. The Python reference and the Java library produce identical reasons for every golden case.
3. Golden cases cover each of the seven reasons at least once.
4. The spec's worked example (1–9 March) is a golden case.
5. No reason or field implies a cause (illness, alcohol, training, stress).
6. The public Java API gains no type that exposes log-space statistics.

### Out of scope

- Causes of a change.
- Text or translations.
- Trends across more than two nights.
- A borderline flag.

### Open questions

- Should `NOT_MEASURED` carry why the night was not measured (too few valid pairs, too many
  artifacts, no recording)? This needs `NightlyRmssd` to keep that reason. Proposed: yes, and add it
  before 0.9.0, so that it is not a breaking change after the first release.

## Decision log

| Date       | Decision                                                                 | Where                                                     |
| ---------- | ------------------------------------------------------------------------ | --------------------------------------------------------- |
| 2026-12-20 | Closed reason codes, no text; compare with previous comparable night     | [ADR 0003](../adr/0003-closed-reason-codes-for-status-changes.md) |
| 2026-12-20 | Seven reasons; borderline flag deferred                                  | [spec](../spec/status-explanation.md)                     |
| 2026-12-20 | A learning night resets the comparison; no maximum-age parameter         | [spec](../spec/status-explanation.md)                     |

## Retrospective

Written after release.
