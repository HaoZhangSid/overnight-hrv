# overnight-hrv

Overnight heart rate variability (HRV) analysis: from published physiology to a production-quality
Java library, verified against a Python reference implementation.

> Work in progress. This project is not affiliated with Garmin or Firstbeat. All algorithms are
> implemented from public scientific literature.

## Repository layout

| Path         | Contents                                                        |
| ------------ | --------------------------------------------------------------- |
| `java/`      | The Java library (Java 17, Gradle)                              |
| `reference/` | Python reference implementation, the source of golden test data |
| `golden/`    | Golden test vectors shared by both implementations              |
| `docs/`      | Algorithm specification and architecture decision records      |

## Build and test

```sh
cd java && ./gradlew build          # compile, format check, Javadoc, tests
cd reference && pip install -e ".[dev]" && pytest
```
