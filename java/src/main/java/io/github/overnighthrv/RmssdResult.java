package io.github.overnighthrv;

import java.util.Objects;
import java.util.OptionalDouble;

/**
 * The RMSSD of one night, or the reason it was withheld, together with the data behind it.
 *
 * <p>Instances are created by {@link RmssdCalculator#calculate(ArtifactDetection)}.
 *
 * @since 0.1.0
 */
public final class RmssdResult {

  private final RmssdStatus status;
  private final OptionalDouble rmssdMillis;
  private final int intervalCount;
  private final int normalCount;
  private final int validPairCount;

  RmssdResult(
      RmssdStatus status,
      OptionalDouble rmssdMillis,
      int intervalCount,
      int normalCount,
      int validPairCount) {
    if (rmssdMillis.isPresent() != (status == RmssdStatus.OK)) {
      throw new IllegalArgumentException(
          "An RMSSD value must be present exactly when status is OK");
    }
    this.status = status;
    this.rmssdMillis = rmssdMillis;
    this.intervalCount = intervalCount;
    this.normalCount = normalCount;
    this.validPairCount = validPairCount;
  }

  /**
   * Returns whether the value could be computed.
   *
   * @return {@link RmssdStatus#OK}, or the reason the value was withheld
   */
  public RmssdStatus status() {
    return status;
  }

  /**
   * Returns the RMSSD in milliseconds.
   *
   * @return the value if {@link #status()} is {@link RmssdStatus#OK}; empty otherwise
   */
  public OptionalDouble rmssdMillis() {
    return rmssdMillis;
  }

  /**
   * Returns the number of analysed intervals.
   *
   * @return the number of intervals
   */
  public int intervalCount() {
    return intervalCount;
  }

  /**
   * Returns the number of intervals labelled {@link BeatStatus#NORMAL}.
   *
   * @return the number of normal intervals
   */
  public int normalCount() {
    return normalCount;
  }

  /**
   * Returns the share of intervals labelled {@link BeatStatus#NORMAL}.
   *
   * @return {@code normalCount / intervalCount}, or 0 when there are no intervals
   */
  public double normalRatio() {
    return intervalCount == 0 ? 0.0 : (double) normalCount / intervalCount;
  }

  /**
   * Returns the number of successive differences the value is based on: adjacent pairs where both
   * intervals are normal.
   *
   * @return the number of valid pairs
   */
  public int validPairCount() {
    return validPairCount;
  }

  @Override
  public boolean equals(Object other) {
    return other instanceof RmssdResult that
        && status == that.status
        && rmssdMillis.equals(that.rmssdMillis)
        && intervalCount == that.intervalCount
        && normalCount == that.normalCount
        && validPairCount == that.validPairCount;
  }

  @Override
  public int hashCode() {
    return Objects.hash(status, rmssdMillis, intervalCount, normalCount, validPairCount);
  }

  @Override
  public String toString() {
    return "RmssdResult[status="
        + status
        + ", rmssdMillis="
        + (rmssdMillis.isPresent() ? rmssdMillis.getAsDouble() : "none")
        + ", intervalCount="
        + intervalCount
        + ", normalCount="
        + normalCount
        + ", validPairCount="
        + validPairCount
        + "]";
  }
}
