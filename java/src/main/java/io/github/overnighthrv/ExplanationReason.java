package io.github.overnighthrv;

/**
 * Why a night has its {@link BaselineStatus}, compared with the previous comparable night.
 *
 * <p>A reason describes how the numbers moved: tonight's value, the normal range, or both. It never
 * claims a cause such as illness, alcohol, stress or training, which RR intervals cannot tell.
 *
 * <p>New constants may be added in later versions. A {@code switch} over this enum should have a
 * {@code default} branch.
 *
 * @see StatusExplainer
 * @since 0.9.0
 */
public enum ExplanationReason {

  /** Tonight has no RMSSD. */
  NOT_MEASURED,

  /** Tonight's baseline is not established yet. */
  STILL_LEARNING,

  /** Tonight is compared with its baseline, but there is no earlier comparable night. */
  FIRST_COMPARISON,

  /** Tonight has the same status as the previous comparable night. */
  UNCHANGED,

  /** Tonight's value alone explains the new status: it gives that status on the old range too. */
  VALUE_MOVED,

  /** Tonight's value would have kept the old status on the old range; the range moved. */
  BASELINE_MOVED,

  /** Neither the value nor the range alone explains the new status; both moved. */
  VALUE_AND_BASELINE_MOVED;

  /** Whether tonight was compared with a previous comparable night. */
  boolean isCompared() {
    return this == UNCHANGED || isMoved();
  }

  /** Whether the status changed, so tonight's value was also judged against the old range. */
  boolean isMoved() {
    return this == VALUE_MOVED || this == BASELINE_MOVED || this == VALUE_AND_BASELINE_MOVED;
  }
}
