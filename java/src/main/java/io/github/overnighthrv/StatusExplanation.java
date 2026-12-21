package io.github.overnighthrv;

import java.time.LocalDate;
import java.util.Objects;
import java.util.Optional;

/**
 * The reason for one night's status, and the night it was compared with.
 *
 * <p>Instances are normally created by {@link StatusExplainer#explain(java.util.List)}. The
 * constructor rejects combinations that contradict the reason, so every instance is consistent.
 *
 * @param date the date of the night
 * @param status the night's status, as in its {@link BaselineAssessment}
 * @param reason why the night has its status
 * @param comparedWithDate the date of the previous comparable night; empty for {@link
 *     ExplanationReason#NOT_MEASURED}, {@link ExplanationReason#STILL_LEARNING} and {@link
 *     ExplanationReason#FIRST_COMPARISON}
 * @param previousStatus the status of the previous comparable night; empty when {@code
 *     comparedWithDate} is empty
 * @param statusOnPreviousBaseline tonight's status judged against the previous comparable night's
 *     normal range; present only for {@link ExplanationReason#VALUE_MOVED}, {@link
 *     ExplanationReason#BASELINE_MOVED} and {@link ExplanationReason#VALUE_AND_BASELINE_MOVED}
 * @since 0.9.0
 */
public record StatusExplanation(
    LocalDate date,
    BaselineStatus status,
    ExplanationReason reason,
    Optional<LocalDate> comparedWithDate,
    Optional<BaselineStatus> previousStatus,
    Optional<BaselineStatus> statusOnPreviousBaseline) {

  /**
   * Creates an explanation, rejecting fields that contradict the reason.
   *
   * @param date the date of the night
   * @param status the night's status
   * @param reason why the night has its status
   * @param comparedWithDate the date of the previous comparable night
   * @param previousStatus the status of the previous comparable night
   * @param statusOnPreviousBaseline tonight's status judged against the previous comparable night's
   *     normal range
   * @throws NullPointerException if an argument is {@code null}
   * @throws IllegalArgumentException if an optional field is present or empty against the rules
   *     above, or if the statuses contradict the reason: {@code UNCHANGED} needs {@code
   *     previousStatus} equal to {@code status}, {@code VALUE_MOVED} needs {@code
   *     statusOnPreviousBaseline} equal to {@code status}, and {@code BASELINE_MOVED} needs {@code
   *     statusOnPreviousBaseline} equal to {@code previousStatus}
   */
  public StatusExplanation {
    Objects.requireNonNull(date, "date");
    Objects.requireNonNull(status, "status");
    Objects.requireNonNull(reason, "reason");
    Objects.requireNonNull(comparedWithDate, "comparedWithDate");
    Objects.requireNonNull(previousStatus, "previousStatus");
    Objects.requireNonNull(statusOnPreviousBaseline, "statusOnPreviousBaseline");
    requirePresentOnlyWhen(reason.isCompared(), comparedWithDate, "comparedWithDate", reason);
    requirePresentOnlyWhen(reason.isCompared(), previousStatus, "previousStatus", reason);
    requirePresentOnlyWhen(
        reason.isMoved(), statusOnPreviousBaseline, "statusOnPreviousBaseline", reason);
    switch (reason) {
      case UNCHANGED -> requireEqual(previousStatus.get(), "previousStatus", status, "status");
      case VALUE_MOVED ->
          requireEqual(
              statusOnPreviousBaseline.get(), "statusOnPreviousBaseline", status, "status");
      case BASELINE_MOVED ->
          requireEqual(
              statusOnPreviousBaseline.get(),
              "statusOnPreviousBaseline",
              previousStatus.get(),
              "previousStatus");
      default -> {
        // The other reasons put no condition on the statuses.
      }
    }
  }

  private static void requirePresentOnlyWhen(
      boolean required, Optional<?> field, String name, ExplanationReason reason) {
    if (field.isPresent() != required) {
      throw new IllegalArgumentException(
          name + " must be " + (required ? "present" : "empty") + " for " + reason);
    }
  }

  private static void requireEqual(
      BaselineStatus actual, String actualName, BaselineStatus expected, String expectedName) {
    if (actual != expected) {
      throw new IllegalArgumentException(
          actualName + " (" + actual + ") must equal " + expectedName + " (" + expected + ")");
    }
  }
}
