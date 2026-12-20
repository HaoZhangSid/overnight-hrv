# ADR 0003: Status changes are explained with a closed set of reason codes

- Status: proposed
- Date: 2026-12-20

## Context

When a night's baseline status changes, the caller needs to know whether tonight's value moved or
the baseline moved (see [status explanation](../spec/status-explanation.md)). The library could
return that as text, as numbers for the caller to interpret, or as a fixed set of codes.

The callers are different kinds of software: an app that shows a sentence to a user, a server that
stores results, and possibly firmware with fixed-size memory. The library has no user interface
and no knowledge of the user's language.

## Decision

Every assessment gets exactly one reason from a closed enum of seven values. Optional fields name
the night it was compared with, that night's status, and tonight's status against that night's
baseline. The library returns no text.

Three choices inside this decision:

1. **Compare with the previous comparable night**, skipping unmeasured nights, rather than the
   night immediately before. Otherwise a single missed night would make the next change
   unexplainable. A learning night starts the comparison over, so the first established night
   after it is a first comparison. This keeps the compared night within the baseline window
   without a new parameter.
2. **Counterfactual with the value first**: tonight's value is judged against the old baseline.
   One fixed order keeps implementations in agreement.
3. **No causes.** Codes describe how numbers moved, never why the body changed.

## Alternatives considered

- **Free-text explanations.** Rejected: text cannot be translated by the caller, is hard to test
  exactly, and cannot be ported to C without string handling.
- **Only return both baselines and let the caller compare.** Rejected: every caller would
  reimplement the same rule, and they would disagree at the boundaries.
- **A continuous attribution** (what share of the change came from the value and what share from
  the baseline). Rejected for now: the status is discrete, so a share has no clear meaning, and it
  invites over-interpretation.
- **A borderline flag in the first version.** Deferred: it is a backward-compatible addition later.

## Consequences

- Adding a reason later is a new enum constant: compatible for callers that handle unknown values,
  but callers using an exhaustive `switch` will need a `default` branch. The Javadoc must say so.
- Golden tests can compare reasons exactly, as long as the generator keeps cases away from both
  range boundaries.
- Wording is entirely the caller's job; a command-line tool can map each code to an English
  sentence.
