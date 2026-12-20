# Performance measurements

Benchmarks live in [`java/src/jmh/`](../../java/src/jmh/java/io/github/overnighthrv/) and run with
`cd java && ./gradlew jmh`. They are run by hand on one machine, never in CI, because shared CI
runners are too noisy for timings. Compare numbers only when they come from the same machine and
the same session.

## 2026-12-20: artifact detection baseline

Before any optimisation, measured on commit `782b362` plus the benchmark itself.

- Machine: AMD Ryzen 7 5800H, 64 GB RAM, Windows 11, laptop on mains power
- JDK: HotSpot 17.0.11
- Input: one synthetic 8-hour night, 28,800 beats around 60 bpm, about 1 % artifacts (fixed seed)
- JMH 1.37: 2 forks, 5 × 1 s warm-up, 5 × 1 s measurement, `-prof gc`
- Raw results: [`results/2026-12-20-artifact-detector-baseline-jdk17.json`](results/2026-12-20-artifact-detector-baseline-jdk17.json)

| Window radius | Time per night (ms) | Time per beat (ns) | Allocated per night (KB) |
| ------------- | ------------------- | ------------------ | ------------------------ |
| 3             | 2.1 ± 0.3           | 74                 | 591                      |
| 5 (default)   | 4.3 ± 0.6           | 150                | 591                      |
| 10            | 9.0 ± 0.2           | 312                | 591                      |
| 20            | 23.3 ± 2.3          | 808                | 591                      |

What the numbers say:

- **Time grows faster than the radius.** Doubling the radius from 5 to 10 doubles the time, and
  from 10 to 20 it grows 2.6 times. That fits sorting up to `2 × radius` neighbours for every
  beat, which costs O(k log k) per beat for k neighbours.
- **Allocation does not depend on the radius.** About 21 bytes per beat, the same for every
  radius. The neighbour buffer is already allocated once per night; the memory goes into the
  arrays and lists that hold one value or status per beat.
- **4.3 ms for a whole night at the default radius.** That is negligible for a phone or a server
  analysing one night. Whether an optimisation is worth its extra code is an open decision,
  recorded in the roadmap; any change must be measured against this table.
