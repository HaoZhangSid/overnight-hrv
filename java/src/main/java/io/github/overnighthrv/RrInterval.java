package io.github.overnighthrv;

/**
 * The time between two consecutive heartbeats, known as an RR interval.
 *
 * <p>An {@code RrInterval} is a raw measurement. It only guarantees that the duration is a finite,
 * positive number. It deliberately accepts values that are physiologically implausible, such as
 * 3000 ms or 150 ms, because detecting those artifacts is the job of the artifact correction step,
 * which needs to see them.
 *
 * @param millis the interval duration in milliseconds; finite and greater than zero
 * @since 0.1.0
 */
public record RrInterval(double millis) {

  /**
   * Creates an RR interval.
   *
   * @param millis the interval duration in milliseconds; finite and greater than zero
   * @throws IllegalArgumentException if {@code millis} is not finite or not greater than zero
   */
  public RrInterval {
    if (!Double.isFinite(millis) || millis <= 0) {
      throw new IllegalArgumentException(
          "RR interval must be a finite, positive number of milliseconds, but was " + millis);
    }
  }

  /**
   * Creates an RR interval from a duration in milliseconds.
   *
   * @param millis the interval duration in milliseconds; finite and greater than zero
   * @return the RR interval
   * @throws IllegalArgumentException if {@code millis} is not finite or not greater than zero
   */
  public static RrInterval ofMillis(double millis) {
    return new RrInterval(millis);
  }
}
