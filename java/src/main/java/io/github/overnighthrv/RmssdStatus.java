package io.github.overnighthrv;

/**
 * Whether an RMSSD value could be computed, and if not, why.
 *
 * @see RmssdCalculator
 * @since 0.1.0
 */
public enum RmssdStatus {

  /** The data was sufficient; the RMSSD value is present. */
  OK,

  /**
   * Fewer adjacent pairs of normal intervals than {@linkplain RmssdCalculator#minValidPairs() the
   * minimum}. Takes precedence over {@link #TOO_MANY_ARTIFACTS}.
   */
  TOO_FEW_VALID_PAIRS,

  /**
   * Enough valid pairs, but the share of normal intervals is below {@linkplain
   * RmssdCalculator#minNormalRatio() the minimum}, which indicates poor sensor contact.
   */
  TOO_MANY_ARTIFACTS
}
