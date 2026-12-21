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

Use **(b)**, in the same shape as the library's other steps:

```java
List<StatusExplanation> explanations = StatusExplainer.withDefaults().explain(assessments);
```

`StatusExplainer` has a private constructor, one shared instance returned by `withDefaults()`, and
an instance method `explain(List<BaselineAssessment>)` that returns an unmodifiable list.
`StatusExplanation` is a record holding the night's date, its status, the reason and three optional
fields; its constructor rejects fields that contradict the reason. `ExplanationReason` is the enum
of reason codes.

## Reasons

- **No change to existing public types.** `BaselineAssessment` and `BaselineAnalyzer` stay as they
  are, so the baseline step can be reviewed and released on its own, and callers who do not need
  explanations see no new fields.
- **One job per class.** `BaselineAnalyzer` compares a night with its window; `StatusExplainer`
  compares two assessments. Each can be read and tested alone.
- **Easy to test.** Tests feed real assessments from `BaselineAnalyzer`, or hand-made ones to hit a
  boundary exactly, and check the explanations.
- **An instance, not a static method**, although the step has no parameters yet. In Java a static
  and an instance `explain(List)` cannot exist side by side, so a static method would block adding
  a builder later. With `withDefaults()` a `builder()` can be added without breaking callers.
- **Optional record components** for the fields that only some reasons have, following the
  precedent of `NightlyRmssd`'s `OptionalDouble` component: the absence is visible in the type
  instead of being a `null`.
- **Tonight's status is in the explanation**, so a caller can say "from within to below normal"
  without pairing two lists by index.

## Consequences

- Callers make two calls instead of one:
  `StatusExplainer.withDefaults().explain(BaselineAnalyzer.withDefaults().assess(nights))`.
- The rule "below / within / above, boundaries count as within" now exists twice in Java: in
  `BaselineAnalyzer` and in `StatusExplainer`. It is three lines and fixed by the spec; the golden
  tests and two unit tests on the exact boundaries catch it if the copies ever disagree. Sharing it
  would mean changing `BaselineAnalyzer`.
- The explainer judges tonight's value against the range in milliseconds, so it takes the
  logarithm of `exp(lower)` and `exp(upper)` again. That round trip can change the last bits; the
  spec's numerical reproducibility section keeps golden cases 1e-9 away from every boundary, so it
  cannot change a golden result.
- The explainer trusts that the list comes from one `BaselineAnalyzer` run. It checks the date
  order, but cannot detect assessments mixed from runs with different parameters.
