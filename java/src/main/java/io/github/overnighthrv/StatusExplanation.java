package io.github.overnighthrv;

import java.time.LocalDate;
import java.util.Objects;
import java.util.Optional;

/**
 * The reason for one night's status, and the night it was compared with.
 *
 * <p>Instances are normally created by {@link StatusExplainer#explain(java.util.List)}, which fills
 * the optional fields as follows: {@code comparedWithDate} and {@code previousStatus} are present
 * for {@link ExplanationReason#UNCHANGED} and the three moved reasons; {@code
 * statusOnPreviousBaseline} only for {@link ExplanationReason#VALUE_MOVED}, {@link
 * ExplanationReason#BASELINE_MOVED} and {@link ExplanationReason#VALUE_AND_BASELINE_MOVED}.
 *
 * @param date the date of the night
 * @param reason why the night has its status
 * @param comparedWithDate the date of the previous comparable night
 * @param previousStatus the status of the previous comparable night
 * @param statusOnPreviousBaseline tonight's status judged against the previous comparable night's
 *     normal range
 * @since 0.9.0
 */
public record StatusExplanation(
    LocalDate date,
    ExplanationReason reason,
    Optional<LocalDate> comparedWithDate,
    Optional<BaselineStatus> previousStatus,
    Optional<BaselineStatus> statusOnPreviousBaseline) {

  /**
   * Creates an explanation.
   *
   * @param date the date of the night
   * @param reason why the night has its status
   * @param comparedWithDate the date of the previous comparable night
   * @param previousStatus the status of the previous comparable night
   * @param statusOnPreviousBaseline tonight's status judged against the previous comparable night's
   *     normal range
   * @throws NullPointerException if an argument is {@code null}
   */
  public StatusExplanation {
    Objects.requireNonNull(date, "date");
    Objects.requireNonNull(reason, "reason");
    Objects.requireNonNull(comparedWithDate, "comparedWithDate");
    Objects.requireNonNull(previousStatus, "previousStatus");
    Objects.requireNonNull(statusOnPreviousBaseline, "statusOnPreviousBaseline");
  }
}
