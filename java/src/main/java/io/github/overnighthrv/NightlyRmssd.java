package io.github.overnighthrv;

import java.time.LocalDate;
import java.util.Objects;
import java.util.OptionalDouble;

/**
 * One night's overnight RMSSD, or the fact that the night was not measured.
 *
 * <p>A night without a value is still worth passing to {@link BaselineAnalyzer}: it is reported as
 * {@link BaselineStatus#NO_MEASUREMENT} instead of silently disappearing from the history.
 *
 * @param date the calendar date of the night
 * @param rmssdMillis the RMSSD in milliseconds; empty if the night was not measured
 * @since 0.1.0
 */
public record NightlyRmssd(LocalDate date, OptionalDouble rmssdMillis) {

  /**
   * Creates a night, rejecting impossible values.
   *
   * @param date the calendar date of the night
   * @param rmssdMillis the RMSSD in milliseconds; empty if the night was not measured
   * @throws NullPointerException if an argument is {@code null}
   * @throws IllegalArgumentException if the RMSSD is not a finite, positive number
   */
  public NightlyRmssd {
    Objects.requireNonNull(date, "date");
    Objects.requireNonNull(rmssdMillis, "rmssdMillis");
    if (rmssdMillis.isPresent()) {
      double value = rmssdMillis.getAsDouble();
      if (!Double.isFinite(value) || value <= 0) {
        throw new IllegalArgumentException(
            "RMSSD must be a finite, positive number of milliseconds, but was " + value);
      }
    }
  }

  /**
   * Creates a measured night.
   *
   * @param date the calendar date of the night
   * @param rmssdMillis the RMSSD in milliseconds
   * @return the night
   */
  public static NightlyRmssd measured(LocalDate date, double rmssdMillis) {
    return new NightlyRmssd(date, OptionalDouble.of(rmssdMillis));
  }

  /**
   * Creates a night without a measurement.
   *
   * @param date the calendar date of the night
   * @return the night
   */
  public static NightlyRmssd notMeasured(LocalDate date) {
    return new NightlyRmssd(date, OptionalDouble.empty());
  }

  /**
   * Creates a night from an RMSSD result: measured if the result has a value, otherwise not.
   *
   * @param date the calendar date of the night
   * @param result the night's RMSSD result
   * @return the night
   */
  public static NightlyRmssd of(LocalDate date, RmssdResult result) {
    return new NightlyRmssd(date, result.rmssdMillis());
  }
}
