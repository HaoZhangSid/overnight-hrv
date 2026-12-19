package io.github.overnighthrv;

import java.util.List;
import java.util.Objects;
import java.util.OptionalDouble;

/**
 * Computes the RMSSD (root mean square of successive differences) of one night of RR intervals.
 *
 * <p>RMSSD reflects beat-to-beat heart rate variation driven by the parasympathetic nervous system;
 * higher values usually mean a more relaxed, better recovered state. Only differences between two
 * adjacent {@linkplain BeatStatus#NORMAL normal} intervals are used, so a difference is never taken
 * across an artifact. When the data is not good enough the value is withheld and {@link
 * RmssdResult#status()} says why. The algorithm is specified in {@code
 * docs/spec/overnight-rmssd.md}.
 *
 * <p>Example:
 *
 * <pre>{@code
 * ArtifactDetection detection = ArtifactDetector.withDefaults().detect(intervals);
 * RmssdResult result = RmssdCalculator.withDefaults().calculate(detection);
 * result.rmssdMillis().ifPresent(rmssd -> show(rmssd));
 * }</pre>
 *
 * <p>Instances are immutable and thread-safe.
 *
 * @since 0.1.0
 */
public final class RmssdCalculator {

  private static final RmssdCalculator DEFAULTS = builder().build();

  private final int minValidPairs;
  private final double minNormalRatio;

  private RmssdCalculator(Builder builder) {
    this.minValidPairs = builder.minValidPairs;
    this.minNormalRatio = builder.minNormalRatio;
  }

  /**
   * Returns a calculator with the default parameters: at least 250 valid pairs and a normal ratio
   * of at least 0.80.
   *
   * @return the default calculator
   */
  public static RmssdCalculator withDefaults() {
    return DEFAULTS;
  }

  /**
   * Returns a builder initialised with the default parameters.
   *
   * @return a new builder
   */
  public static Builder builder() {
    return new Builder();
  }

  /**
   * Computes the RMSSD from labelled intervals.
   *
   * @param detection the intervals of one sleep period with their artifact detection statuses
   * @return the RMSSD, or the reason it was withheld
   * @throws NullPointerException if {@code detection} is {@code null}
   */
  public RmssdResult calculate(ArtifactDetection detection) {
    Objects.requireNonNull(detection, "detection");
    List<RrInterval> intervals = detection.intervals();
    List<BeatStatus> statuses = detection.statuses();

    double sumOfSquares = 0.0;
    int validPairCount = 0;
    for (int k = 0; k + 1 < intervals.size(); k++) {
      if (statuses.get(k) == BeatStatus.NORMAL && statuses.get(k + 1) == BeatStatus.NORMAL) {
        double difference = intervals.get(k + 1).millis() - intervals.get(k).millis();
        sumOfSquares += difference * difference;
        validPairCount++;
      }
    }

    int intervalCount = detection.size();
    int normalCount = detection.normalCount();
    RmssdStatus status = statusFor(validPairCount, intervalCount, normalCount);
    OptionalDouble rmssd =
        status == RmssdStatus.OK
            ? OptionalDouble.of(Math.sqrt(sumOfSquares / validPairCount))
            : OptionalDouble.empty();
    return new RmssdResult(status, rmssd, intervalCount, normalCount, validPairCount);
  }

  private RmssdStatus statusFor(int validPairCount, int intervalCount, int normalCount) {
    if (validPairCount < minValidPairs) {
      return RmssdStatus.TOO_FEW_VALID_PAIRS;
    }
    double normalRatio = (double) normalCount / intervalCount;
    if (normalRatio < minNormalRatio) {
      return RmssdStatus.TOO_MANY_ARTIFACTS;
    }
    return RmssdStatus.OK;
  }

  /**
   * Returns the minimum number of valid pairs needed for a value.
   *
   * @return the minimum number of adjacent pairs of normal intervals, inclusive
   */
  public int minValidPairs() {
    return minValidPairs;
  }

  /**
   * Returns the minimum share of normal intervals needed for a value.
   *
   * @return the minimum normal ratio, inclusive
   */
  public double minNormalRatio() {
    return minNormalRatio;
  }

  @Override
  public String toString() {
    return "RmssdCalculator[minValidPairs="
        + minValidPairs
        + ", minNormalRatio="
        + minNormalRatio
        + "]";
  }

  /**
   * Configures an {@link RmssdCalculator}. Every parameter starts at its default value.
   *
   * <p>Builders are not thread-safe.
   *
   * @since 0.1.0
   */
  public static final class Builder {

    private int minValidPairs = 250; // 5 minutes, the standard short-term recording, at 50 bpm
    private double minNormalRatio = 0.80; // more than 1 in 5 rejected means poor sensor contact

    private Builder() {}

    /**
     * Sets the minimum number of adjacent pairs of normal intervals needed for a value.
     *
     * @param minValidPairs the minimum, inclusive; at least 1; default 250
     * @return this builder
     */
    public Builder minValidPairs(int minValidPairs) {
      this.minValidPairs = minValidPairs;
      return this;
    }

    /**
     * Sets the minimum share of normal intervals needed for a value.
     *
     * @param minNormalRatio the minimum, inclusive; between 0 and 1; default 0.80
     * @return this builder
     */
    public Builder minNormalRatio(double minNormalRatio) {
      this.minNormalRatio = minNormalRatio;
      return this;
    }

    /**
     * Creates the calculator.
     *
     * @return a new calculator with this builder's parameters
     * @throws IllegalArgumentException if the minimum number of valid pairs is less than 1, or the
     *     minimum normal ratio is not between 0 and 1
     */
    public RmssdCalculator build() {
      if (minValidPairs < 1) {
        throw new IllegalArgumentException(
            "Minimum number of valid pairs must be at least 1, but was " + minValidPairs);
      }
      if (!(minNormalRatio >= 0 && minNormalRatio <= 1)) {
        throw new IllegalArgumentException(
            "Minimum normal ratio must be between 0 and 1, but was " + minNormalRatio);
      }
      return new RmssdCalculator(this);
    }
  }
}
