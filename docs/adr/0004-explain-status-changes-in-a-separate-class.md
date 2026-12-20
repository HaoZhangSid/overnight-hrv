# ADR 0004: Status explanations come from a separate `StatusExplainer`

- Status: proposed
- Date: 2026-12-20

## Context

The [status explanation](../spec/status-explanation.md) gives every baseline assessment a reason
code ([ADR 0003](0003-closed-reason-codes-for-status-changes.md)). The Java library needs a way for
callers to get those explanations. Two designs were considered:

- **(a)** `BaselineAnalyzer` fills a new `BaselineAssessment.explanation()` while it assesses.
- **(b)** A separate `StatusExplainer` takes the `List<BaselineAssessment>` that
  `BaselineAnalyzer` returns and gives back one `StatusExplanation` per assessment.

The spec computes the explanation only from what an assessment already publishes: the status, the
night's RMSSD and the normal range boundaries in milliseconds. Nothing private to
`BaselineAnalyzer` is needed.

## Decision

Use **(b)**: a final class `StatusExplainer` with one static method,
`explain(List<BaselineAssessment>)`, returning an unmodifiable `List<StatusExplanation>`.
`StatusExplanation` is a record; `ExplanationReason` is the enum of reason codes.

## Reasons

- **No change to existing public types.** `BaselineAssessment` and `BaselineAnalyzer` stay as they
  are, so the baseline step can be reviewed and released on its own, and callers who do not need
  explanations see no new fields.
- **One job per class.** `BaselineAnalyzer` compares a night with its window; `StatusExplainer`
  compares two assessments. Each can be read and tested alone.
- **Easy to test.** Tests feed real assessments from `BaselineAnalyzer` and check the
  explanations; no analyzer internals are involved.
- **Static, not an instance with a builder**, because the step has no parameters. If one is ever
  needed, a builder can be added next to the static method without breaking callers.

## Consequences

- Callers make two calls instead of one:
  `StatusExplainer.explain(BaselineAnalyzer.withDefaults().assess(nights))`.
- The rule "below / within / above, boundaries count as within" now exists twice in Java: in
  `BaselineAnalyzer` and in `StatusExplainer`. It is three lines and fixed by the spec; the golden
  tests catch it if the two ever disagree. Sharing it would mean changing `BaselineAnalyzer`.
- The explainer trusts that the list comes from one `BaselineAnalyzer` run. It checks the date
  order, but cannot detect assessments mixed from runs with different parameters.
