package io.github.overnighthrv;

/**
 * How one night compares with the person's own baseline.
 *
 * @see BaselineAnalyzer
 * @since 0.1.0
 */
public enum BaselineStatus {

  /** The night has no RMSSD. The baseline is still reported if it is established. */
  NO_MEASUREMENT,

  /** Not enough measured nights yet to know what is normal for this person. */
  BASELINE_LEARNING,

  /** Below the person's normal range. */
  BELOW_NORMAL,

  /** Inside the person's normal range, bounds included. */
  WITHIN_NORMAL,

  /** Above the person's normal range. */
  ABOVE_NORMAL
}
