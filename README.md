# overnight-hrv

Overnight heart rate variability (HRV) analysis: from published physiology to a production-quality
Java library, verified against a Python reference implementation.

> Work in progress. This project is not affiliated with Garmin or Firstbeat. All algorithms are
> implemented from public scientific literature.

## What it does

A wearable records the time between heartbeats (RR intervals) all night. The library turns that
into one answer: **was last night normal for this person?**

```
RR intervals ──► artifact detection ──► overnight RMSSD ──► personal baseline
                 drop missed/extra       one HRV value,      below / within / above
                 beats and noise         or "not enough      your own normal range
                                         good data"
```

Each step refuses to guess: when the data is too poor, the result says why instead of showing a
misleading number.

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
  makes these tests fail, which confirms they test something.
- **CI** builds on Java 17, 21 and 25 with formatting, Javadoc and lint checks as errors.

| Step               | Spec | Python | Java |
| ------------------ | :--: | :----: | :--: |
| Artifact detection |  ✅  |   ✅   |  ✅  |
| Overnight RMSSD    |  ✅  |   ✅   |  ✅  |
| Personal baseline  |  ✅  |   ✅   |  ✅  |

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
