package io.github.overnighthrv;

import io.github.overnighthrv.internal.Medians;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;

/**
 * Labels each RR interval as normal or as an artifact.
 *
 * <p>Wearable sensors miss beats, detect extra ones and pick up motion noise. Each of those
 * produces RR intervals that would distort HRV metrics, so they are labelled before any metric is
 * computed. Detection only labels intervals; it never removes, moves or invents beats.
 *
 * <p>Each interval goes through two checks, as specified in {@code
 * docs/spec/artifact-detection.md}:
 *
 * <ol>
 *   <li>It must lie within the plausible range, otherwise it is {@link BeatStatus#OUT_OF_RANGE}.
 *   <li>It must not differ from the median of its in-range neighbours, up to {@linkplain
 *       Builder#windowRadius(int) the window radius} on each side, by more than {@linkplain
 *       Builder#relativeThreshold(double) the relative threshold} of that median. Otherwise it is
 *       {@link BeatStatus#DEVIATES_FROM_LOCAL_MEDIAN}. An interval without in-range neighbours
 *       passes this check.
 * </ol>
 *
 * <p>Example:
 *
 * <pre>{@code
 * ArtifactDetector detector = ArtifactDetector.withDefaults();
 * ArtifactDetection result = detector.detect(intervals);
 * int usableBeats = result.normalCount();
 * }</pre>
 *
 * <p>Instances are immutable and thread-safe.
 *
 * @since 0.1.0
 */
public final class ArtifactDetector {

  private static final ArtifactDetector DEFAULTS = builder().build();

  private final double minPlausibleMillis;
  private final double maxPlausibleMillis;
  private final double relativeThreshold;
  private final int windowRadius;

  private ArtifactDetector(Builder builder) {
    this.minPlausibleMillis = builder.minPlausibleMillis;
    this.maxPlausibleMillis = builder.maxPlausibleMillis;
    this.relativeThreshold = builder.relativeThreshold;
    this.windowRadius = builder.windowRadius;
  }

  /**
   * Returns a detector with the default parameters: plausible range 300–2000 ms, relative threshold
   * 0.20 and window radius 5.
   *
   * @return the default detector
   */
  public static ArtifactDetector withDefaults() {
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
   * Labels every interval.
   *
   * @param intervals the RR intervals in recording order; may be empty
   * @return one status per interval, in the same order
   * @throws NullPointerException if {@code intervals} or any of its elements is {@code null}
   */
  public ArtifactDetection detect(List<RrInterval> intervals) {
    double[] millis = toMillis(intervals);
    boolean[] inRange = new boolean[millis.length];
    for (int i = 0; i < millis.length; i++) {
      inRange[i] = millis[i] >= minPlausibleMillis && millis[i] <= maxPlausibleMillis;
    }

    double[] neighbourBuffer = new double[2 * windowRadius];
    List<BeatStatus> statuses = new ArrayList<>(millis.length);
    for (int i = 0; i < millis.length; i++) {
      if (!inRange[i]) {
        statuses.add(BeatStatus.OUT_OF_RANGE);
      } else if (deviatesFromLocalMedian(millis, inRange, i, neighbourBuffer)) {
        statuses.add(BeatStatus.DEVIATES_FROM_LOCAL_MEDIAN);
      } else {
        statuses.add(BeatStatus.NORMAL);
      }
    }
    return new ArtifactDetection(intervals, statuses);
  }

  private boolean deviatesFromLocalMedian(
      double[] millis, boolean[] inRange, int index, double[] neighbourBuffer) {
    int first = Math.max(0, index - windowRadius);
    int last = Math.min(millis.length - 1, index + windowRadius);
    int neighbourCount = 0;
    for (int j = first; j <= last; j++) {
      if (j != index && inRange[j]) {
        neighbourBuffer[neighbourCount++] = millis[j];
      }
    }
    if (neighbourCount == 0) {
      return false;
    }

    double localMedian = Medians.medianInPlace(neighbourBuffer, neighbourCount);
    return Math.abs(millis[index] - localMedian) > relativeThreshold * localMedian;
  }

  private static double[] toMillis(List<RrInterval> intervals) {
    Objects.requireNonNull(intervals, "intervals");
    double[] millis = new double[intervals.size()];
    for (int i = 0; i < millis.length; i++) {
      millis[i] = Objects.requireNonNull(intervals.get(i), "intervals contains null").millis();
    }
    return millis;
  }

  /**
   * Returns the shortest interval, in milliseconds, that is still plausible.
   *
   * @return the lower bound of the plausible range, inclusive
   */
  public double minPlausibleMillis() {
    return minPlausibleMillis;
  }

  /**
   * Returns the longest interval, in milliseconds, that is still plausible.
   *
   * @return the upper bound of the plausible range, inclusive
   */
  public double maxPlausibleMillis() {
    return maxPlausibleMillis;
  }

  /**
   * Returns how far, as a fraction of the local median, an interval may deviate from it.
   *
   * @return the relative threshold
   */
  public double relativeThreshold() {
    return relativeThreshold;
  }

  /**
   * Returns how many neighbours on each side form an interval's local context.
   *
   * @return the window radius
   */
  public int windowRadius() {
    return windowRadius;
  }

  @Override
  public String toString() {
    return "ArtifactDetector[minPlausibleMillis="
        + minPlausibleMillis
        + ", maxPlausibleMillis="
        + maxPlausibleMillis
        + ", relativeThreshold="
        + relativeThreshold
        + ", windowRadius="
        + windowRadius
        + "]";
  }

  /**
   * Configures an {@link ArtifactDetector}. Every parameter starts at its default value.
   *
   * <p>Builders are not thread-safe.
   *
   * @since 0.1.0
   */
  public static final class Builder {

    private double minPlausibleMillis = 300.0; // 200 beats per minute
    private double maxPlausibleMillis = 2000.0; // 30 beats per minute
    private double relativeThreshold = 0.20; // the widely used "20 % rule"
    private int windowRadius = 5; // about 10 s of context at 60 beats per minute

    private Builder() {}

    /**
     * Sets the plausible range. Intervals outside it are {@link BeatStatus#OUT_OF_RANGE}.
     *
     * @param minMillis the shortest plausible interval in milliseconds, inclusive; default 300
     * @param maxMillis the longest plausible interval in milliseconds, inclusive; default 2000
     * @return this builder
     */
    public Builder plausibleRangeMillis(double minMillis, double maxMillis) {
      this.minPlausibleMillis = minMillis;
      this.maxPlausibleMillis = maxMillis;
      return this;
    }

    /**
     * Sets how far, as a fraction of the local median, an interval may deviate from it.
     *
     * @param relativeThreshold the threshold; greater than zero; default 0.20
     * @return this builder
     */
    public Builder relativeThreshold(double relativeThreshold) {
      this.relativeThreshold = relativeThreshold;
      return this;
    }

    /**
     * Sets how many neighbours on each side form an interval's local context.
     *
     * @param windowRadius the number of neighbours on each side; at least 1; default 5
     * @return this builder
     */
    public Builder windowRadius(int windowRadius) {
      this.windowRadius = windowRadius;
      return this;
    }

    /**
     * Creates the detector.
     *
     * @return a new detector with this builder's parameters
     * @throws IllegalArgumentException if the plausible range does not satisfy {@code 0 < min <
     *     max}, the relative threshold is not greater than zero, or the window radius is less than
     *     1
     */
    public ArtifactDetector build() {
      if (!(0 < minPlausibleMillis && minPlausibleMillis < maxPlausibleMillis)
          || !Double.isFinite(maxPlausibleMillis)) {
        throw new IllegalArgumentException(
            "Plausible range must satisfy 0 < min < max, but was ["
                + minPlausibleMillis
                + ", "
                + maxPlausibleMillis
                + "]");
      }
      if (!(relativeThreshold > 0) || !Double.isFinite(relativeThreshold)) {
        throw new IllegalArgumentException(
            "Relative threshold must be a finite number greater than zero, but was "
                + relativeThreshold);
      }
      if (windowRadius < 1) {
        throw new IllegalArgumentException(
            "Window radius must be at least 1, but was " + windowRadius);
      }
      return new ArtifactDetector(this);
    }
  }
}
