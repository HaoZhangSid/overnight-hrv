# overnight-hrv

Overnight heart rate variability (HRV) analysis: from published physiology to a tested Java library,
verified against a Python reference implementation.

> Work in progress. This project is not affiliated with Garmin or Firstbeat. All algorithms are
> implemented from public scientific literature.

## What it does

A wearable records the time between heartbeats (RR intervals) all night. The library turns that
into one answer: **was last night normal for this person?**

```
RR intervals ──► artifact detection ──► overnight RMSSD ──► personal baseline
                 label missed/extra      one HRV value,      below / within / above
                 beats and noise         or "not enough      your own normal range
                                         good data"
```

Each step refuses to guess: when the data is too poor, the result says why instead of showing a
misleading number.

![Overnight RMSSD over 60 synthetic nights with the personal normal range](docs/images/baseline-example.png)

*Synthetic data, drawn by [`plot_baseline.py`](reference/scripts/plot_baseline.py). Five nights
about 30 % lower, as during an illness, are all flagged. With a range of ±1 standard deviation,
roughly one ordinary night in six also falls below it; this is by design, and detecting
**sustained** deviations is planned next.*

## Usage

```java
ArtifactDetection detection = ArtifactDetector.withDefaults().detect(rrIntervals);
RmssdResult rmssd = RmssdCalculator.withDefaults().calculate(detection);
history.add(NightlyRmssd.of(today, rmssd));

List<BaselineAssessment> assessments = BaselineAnalyzer.withDefaults().assess(history);
BaselineAssessment tonight = assessments.get(assessments.size() - 1);
// tonight.status()            -> BELOW_NORMAL
// tonight.relativeDeviation() -> -0.40, i.e. 40 % below the typical value
```

This exact code runs in [`PipelineExampleTest`](java/src/test/java/io/github/overnighthrv/PipelineExampleTest.java).

## How it is built

- **Specification first.** Every algorithm has a written spec with a worked example and
  references: [artifact detection](docs/spec/artifact-detection.md),
  [overnight RMSSD](docs/spec/overnight-rmssd.md), [personal baseline](docs/spec/personal-baseline.md).
- **Python reference, Java library.** Each algorithm is prototyped in readable Python, then
  implemented in Java 17 (immutable types, builders, no nulls, fail-fast validation).
- **Golden test vectors.** The Python reference writes inputs and expected outputs to
  [`golden/`](golden/); the Java tests must reproduce them. Deliberately breaking an algorithm
  (for example, using the population instead of the sample standard deviation) makes most golden
  cases fail, which confirms they test something.
- **Checked on real annotated heartbeats.** On the MIT-BIH Arrhythmia Database the detector cuts
  the median RMSSD error from about 100 % to about 10 %, but its quality gate cannot see the beats
  it misses: 9 of 28 returned values were more than 25 % off ([report](docs/validation/mit-bih.md);
  an engineering check, not a clinical validation).
- **CI** builds on Java 17, 21 and 25 with formatting, Javadoc and lint checks as errors.

| Step               | Spec | Python | Java |
| ------------------ | :--: | :----: | :--: |
| Artifact detection |  ✅  |   ✅   |  ✅  |
| Overnight RMSSD    |  ✅  |   ✅   |  ✅  |
| Personal baseline  |  ✅  |   ✅   |  ✅  |

## How I used AI tools

I built this project with [Claude Code](https://claude.com/claude-code), an AI coding assistant,
and want to be transparent about the split of work.

- **AI wrote most of the code**, the specs and the tests, in small steps that each ended in a
  commit. The first phase (everything up to this README) was generated in one AI-assisted session
  on 20 December 2026, faster than I could review it. I am reviewing it line by line, and my
  findings land as separate commits.
- **I set the direction and the constraints:** which problem to solve, the Java version, the clean
  code and API design standards, and the rule that work only counts as done once I understand
  every line of it.
- **Correctness does not rest on trusting the AI.** Each algorithm is pinned down three ways: a
  written spec with a hand-checkable worked example, a second implementation in another language
  that must reproduce the golden vectors, and a deliberate-bug check showing that the tests fail
  when the code is wrong.

These checks caught real AI mistakes, for example:

- A worked example in the RMSSD spec said the uncorrected value would be about 418 ms; computing it
  gave about 450 ms.
- A golden case named "too many artifacts" did not actually trigger that rule, because many random
  spikes landed within normal values.
- A golden case claimed to test inclusive range bounds, but also triggered a different rule, so it
  proved nothing; it was split into precise cases.
- A Java test expected old nights to have left the baseline window, but used the 28-day default
  window, in which they had not; the test, not the code, was wrong.

## Repository layout

| Path         | Contents                                                        |
| ------------ | --------------------------------------------------------------- |
| `java/`      | The Java library (Java 17, Gradle)                              |
| `reference/` | Python reference implementation, the source of golden test data |
| `golden/`    | Golden test vectors shared by both implementations              |
| `docs/`      | Algorithm specifications and architecture decision records      |

## Build and test

```sh
cd java && ./gradlew build          # compile, format check, Javadoc, tests
cd reference && pip install -e ".[dev]" && pytest
```

## License

[Apache License 2.0](LICENSE)
