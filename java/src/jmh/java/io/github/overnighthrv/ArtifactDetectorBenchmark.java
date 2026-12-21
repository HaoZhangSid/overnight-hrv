package io.github.overnighthrv;

import java.util.List;
import java.util.concurrent.TimeUnit;
import org.openjdk.jmh.annotations.Benchmark;
import org.openjdk.jmh.annotations.BenchmarkMode;
import org.openjdk.jmh.annotations.Fork;
import org.openjdk.jmh.annotations.Measurement;
import org.openjdk.jmh.annotations.Mode;
import org.openjdk.jmh.annotations.OutputTimeUnit;
import org.openjdk.jmh.annotations.Param;
import org.openjdk.jmh.annotations.Scope;
import org.openjdk.jmh.annotations.Setup;
import org.openjdk.jmh.annotations.State;
import org.openjdk.jmh.annotations.Warmup;

/**
 * Measures artifact detection on one synthetic 8-hour night (28,800 beats at 60 bpm).
 *
 * <p>The window radius is varied because the local median check sorts up to {@code 2 * radius}
 * neighbours for every beat, so its cost should grow with the radius. The default radius is 5.
 */
@State(Scope.Benchmark)
@BenchmarkMode(Mode.AverageTime)
@OutputTimeUnit(TimeUnit.MICROSECONDS)
@Warmup(iterations = 5, time = 1)
@Measurement(iterations = 5, time = 1)
@Fork(2)
public class ArtifactDetectorBenchmark {

  private static final int EIGHT_HOURS_AT_60_BPM = 8 * 60 * 60;

  @Param({"3", "5", "10", "20"})
  public int windowRadius;

  private List<RrInterval> night;
  private ArtifactDetector detector;

  /** Builds the input once per trial, so its cost is not measured. */
  @Setup
  public void setUp() {
    night = SyntheticNight.generate(EIGHT_HOURS_AT_60_BPM, 42);
    detector = ArtifactDetector.builder().windowRadius(windowRadius).build();
  }

  /** Returning the result keeps the JIT compiler from removing the work as dead code. */
  @Benchmark
  public ArtifactDetection detect() {
    return detector.detect(night);
  }
}
