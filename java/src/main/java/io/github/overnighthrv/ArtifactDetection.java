package io.github.overnighthrv;

import java.util.List;
import java.util.Objects;

/**
 * The result of artifact detection: every input interval together with its status.
 *
 * <p>Instances are created by {@link ArtifactDetector#detect(List)}. The lists returned by this
 * class are unmodifiable.
 *
 * @since 0.1.0
 */
public final class ArtifactDetection {

  private final List<RrInterval> intervals;
  private final List<BeatStatus> statuses;
  private final int artifactCount;

  ArtifactDetection(List<RrInterval> intervals, List<BeatStatus> statuses) {
    if (intervals.size() != statuses.size()) {
      throw new IllegalArgumentException(
          "Expected one status per interval, but got "
              + statuses.size()
              + " statuses for "
              + intervals.size()
              + " intervals");
    }
    this.intervals = List.copyOf(intervals);
    this.statuses = List.copyOf(statuses);
    this.artifactCount = (int) this.statuses.stream().filter(BeatStatus::isArtifact).count();
  }

  /**
   * Returns the analysed intervals, in recording order.
   *
   * @return the intervals; unmodifiable
   */
  public List<RrInterval> intervals() {
    return intervals;
  }

  /**
   * Returns the status of each interval, at the same position as the interval.
   *
   * @return the statuses; unmodifiable
   */
  public List<BeatStatus> statuses() {
    return statuses;
  }

  /**
   * Returns the number of analysed intervals.
   *
   * @return the number of intervals; zero for empty input
   */
  public int size() {
    return intervals.size();
  }

  /**
   * Returns how many intervals were labelled as artifacts.
   *
   * @return the number of intervals whose status {@linkplain BeatStatus#isArtifact() is an
   *     artifact}
   */
  public int artifactCount() {
    return artifactCount;
  }

  /**
   * Returns how many intervals were labelled {@link BeatStatus#NORMAL}.
   *
   * @return the number of normal intervals
   */
  public int normalCount() {
    return size() - artifactCount;
  }

  @Override
  public boolean equals(Object other) {
    return other instanceof ArtifactDetection that
        && intervals.equals(that.intervals)
        && statuses.equals(that.statuses);
  }

  @Override
  public int hashCode() {
    return Objects.hash(intervals, statuses);
  }

  @Override
  public String toString() {
    return "ArtifactDetection[size=" + size() + ", artifactCount=" + artifactCount + "]";
  }
}
