package io.github.overnighthrv;

/**
 * The label that artifact detection gives one RR interval.
 *
 * @see ArtifactDetector
 * @since 0.1.0
 */
public enum BeatStatus {

  /** The interval passed every check and can be used for HRV metrics. */
  NORMAL,

  /** The interval lies outside the detector's physiologically plausible range. */
  OUT_OF_RANGE,

  /** The interval is in range but differs too much from the median of its neighbours. */
  DEVIATES_FROM_LOCAL_MEDIAN;

  /**
   * Returns whether this status marks an artifact.
   *
   * @return {@code true} for every status except {@link #NORMAL}
   */
  public boolean isArtifact() {
    return this != NORMAL;
  }
}
