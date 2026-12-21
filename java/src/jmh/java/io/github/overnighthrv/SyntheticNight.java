package io.github.overnighthrv;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/** Generates a reproducible night of RR intervals with a small share of artifacts. */
final class SyntheticNight {

  private static final double MEAN_MILLIS = 1000;
  private static final double NOISE_SD_MILLIS = 40;
  private static final double SLOW_WAVE_MILLIS = 80;
  private static final double ARTIFACT_SHARE = 0.01;

  private SyntheticNight() {}

  /**
   * Returns {@code beatCount} intervals around 60 bpm with a slow drift and Gaussian noise. About
   * one beat in a hundred is an artifact: half of them missed beats (double length), half extra
   * beats (half length).
   */
  static List<RrInterval> generate(int beatCount, long seed) {
    Random random = new Random(seed);
    List<RrInterval> intervals = new ArrayList<>(beatCount);
    for (int i = 0; i < beatCount; i++) {
      double slowWave = SLOW_WAVE_MILLIS * Math.sin(2 * Math.PI * i / beatCount);
      double millis = MEAN_MILLIS + slowWave + NOISE_SD_MILLIS * random.nextGaussian();
      if (random.nextDouble() < ARTIFACT_SHARE) {
        millis *= random.nextBoolean() ? 2 : 0.5;
      }
      intervals.add(RrInterval.ofMillis(millis));
    }
    return List.copyOf(intervals);
  }
}
