# ADR 0001: `RrInterval` accepts physiologically implausible values

- Status: accepted
- Date: 2026-12-19

## Context

`RrInterval` is the library's most basic value type. It could reject anything outside a
physiologically plausible range (roughly 300–2000 ms), or only reject values that cannot be
measurements at all (zero, negative, NaN, infinite).

Real sensor data contains artifacts: missed beats show up as very long intervals, and extra
detected beats as very short ones. Finding and correcting those artifacts is a core algorithm
step that needs to see the bad values, and record where they were.

## Decision

`RrInterval` only rejects values that are not finite or not greater than zero. Plausibility is
judged later, by the artifact correction step, where the thresholds are documented and tested.

## Consequences

- Callers can feed raw sensor data straight into the library without pre-filtering it.
- Every consumer of `RrInterval` must not assume the value is plausible; the artifact correction
  step is the only place that decides.
- The Python reference (`validate_rr_intervals`) follows the same rule, so golden test vectors can
  include artifacts.
