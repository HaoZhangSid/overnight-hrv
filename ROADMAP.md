# Roadmap

## 0.9.0: foundation

- A documented error model: programming errors throw, data problems are statuses in the result.
- Correctness and wording fixes found while reviewing the first phase.
- Benchmarks of the artifact detector before any optimisation.

## 1.0.0: explanations

- Explain why a night's status changed (tonight's value or the baseline moved) with a closed set of
  reason codes.
- Record which spec versions and parameters produced each result.
- Read RR interval files and analyse them from a command-line tool.
- Validation against annotated PhysioNet recordings and my own chest-strap nights.

## Later

- A streaming API for device-side use.
- A small C99 port that passes the same golden test vectors.
