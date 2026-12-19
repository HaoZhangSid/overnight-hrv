package io.github.overnighthrv;

import java.time.LocalDate;
import java.util.Objects;
import java.util.Optional;
import java.util.OptionalDouble;

/**
 * How one night compares with the baseline built from the nights before it.
 *
 * <p>Instances are created by {@link BaselineAnalyzer#assess(java.util.List)}.
 *
 * @since 0.1.0
 */
public final class BaselineAssessment {

  private final NightlyRmssd night;
  private final BaselineStatus status;
  private final int baselineNightCount;
  private final Optional<NormalRange> normalRange;

  BaselineAssessment(
      NightlyRmssd night,
      BaselineStatus status,
      int baselineNightCount,
      Optional<NormalRange> normalRange) {
    this.night = night;
    this.status = status;
    this.baselineNightCount = baselineNightCount;
    this.normalRange = normalRange;
  }

  /**
   * Returns the date of the night.
   *
   * @return the date
   */
  public LocalDate date() {
    return night.date();
  }

  /**
   * Returns how the night compares with the baseline.
   *
   * @return the status
   */
  public BaselineStatus status() {
    return status;
  }

  /**
   * Returns the night's RMSSD.
   *
   * @return the RMSSD in milliseconds; empty if the night was not measured
   */
  public OptionalDouble rmssdMillis() {
    return night.rmssdMillis();
  }

  /**
   * Returns the number of measured nights the baseline is built from. While the baseline is being
   * learned this shows the progress, for example "3 of 7 nights".
   *
   * @return the number of measured nights inside the baseline window, excluding this night
   */
  public int baselineNightCount() {
    return baselineNightCount;
  }

  /**
   * Returns the person's normal range.
   *
   * @return the range; empty while the baseline is being learned
   */
  public Optional<NormalRange> normalRange() {
    return normalRange;
  }

  /**
   * Returns how far the night is from the typical value, as a fraction: -0.18 means 18 % below.
   *
   * @return {@code rmssd / typical - 1}; empty if the night was not measured or the baseline is
   *     being learned
   */
  public OptionalDouble relativeDeviation() {
    OptionalDouble rmssd = night.rmssdMillis();
    if (rmssd.isEmpty() || normalRange.isEmpty()) {
      return OptionalDouble.empty();
    }
    return OptionalDouble.of(rmssd.getAsDouble() / normalRange.get().typicalMillis() - 1);
  }

  @Override
  public boolean equals(Object other) {
    return other instanceof BaselineAssessment that
        && night.equals(that.night)
        && status == that.status
        && baselineNightCount == that.baselineNightCount
        && normalRange.equals(that.normalRange);
  }

  @Override
  public int hashCode() {
    return Objects.hash(night, status, baselineNightCount, normalRange);
  }

  @Override
  public String toString() {
    return "BaselineAssessment[date="
        + date()
        + ", status="
        + status
        + ", rmssdMillis="
        + (rmssdMillis().isPresent() ? rmssdMillis().getAsDouble() : "none")
        + ", baselineNightCount="
        + baselineNightCount
        + ", normalRange="
        + normalRange.map(NormalRange::toString).orElse("none")
        + "]";
  }
}
