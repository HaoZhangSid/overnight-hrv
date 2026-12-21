package io.github.overnighthrv;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/**
 * Explains why each night has its baseline status.
 *
 * <p>A status can change because tonight's RMSSD moved or because the normal range it is compared
 * with moved. Each night is compared with the previous comparable night: the most recent earlier
 * night that is below, within or above normal. Unmeasured nights are skipped. A night whose
 * baseline is being learned starts the comparison over. The reason says how the numbers moved,
 * never why. The algorithm is specified in {@code docs/spec/status-explanation.md}.
 *
 * <p>Example:
 *
 * <pre>{@code
 * List<BaselineAssessment> assessments = BaselineAnalyzer.withDefaults().assess(nights);
 * List<StatusExplanation> explanations = StatusExplainer.withDefaults().explain(assessments);
 * if (!explanations.isEmpty()) {
 *   StatusExplanation tonight = explanations.get(explanations.size() - 1);
 *   if (tonight.reason() == ExplanationReason.BASELINE_MOVED) {
 *     say("Your value would have been " + tonight.statusOnPreviousBaseline().get()
 *         + " on your previous range; the range moved.");
 *   }
 * }
 * }</pre>
 *
 * <p>Instances are immutable and thread-safe.
 *
 * @since 0.9.0
 */
public final class StatusExplainer {

  private static final StatusExplainer DEFAULTS = new StatusExplainer();

  private StatusExplainer() {}

  /**
   * Returns the explainer. The explanation has no parameters yet, so this is the only instance.
   *
   * @return the default explainer
   */
  public static StatusExplainer withDefaults() {
    return DEFAULTS;
  }

  /**
   * Explains every assessment.
   *
   * @param assessments the assessments of one sequence of nights, as returned by {@link
   *     BaselineAnalyzer#assess(List)}, in strictly increasing date order
   * @return one explanation per assessment, in the same order; unmodifiable
   * @throws NullPointerException if {@code assessments} or any of its elements is {@code null}
   * @throws IllegalArgumentException if the dates are not strictly increasing
   */
  public List<StatusExplanation> explain(List<BaselineAssessment> assessments) {
    List<BaselineAssessment> input = List.copyOf(assessments); // also rejects null elements
    requireStrictlyIncreasingDates(input);
    List<StatusExplanation> explanations = new ArrayList<>(input.size());
    Optional<BaselineAssessment> previousComparable = Optional.empty();
    for (BaselineAssessment tonight : input) {
      explanations.add(explainNight(tonight, previousComparable));
      if (tonight.status() == BaselineStatus.BASELINE_LEARNING) {
        previousComparable = Optional.empty(); // the baseline is learned again, so start over
      } else if (isComparable(tonight.status())) {
        previousComparable = Optional.of(tonight);
      }
    }
    return List.copyOf(explanations);
  }

  private static StatusExplanation explainNight(
      BaselineAssessment tonight, Optional<BaselineAssessment> previousComparable) {
    if (tonight.status() == BaselineStatus.NO_MEASUREMENT) {
      return notCompared(tonight, ExplanationReason.NOT_MEASURED);
    }
    if (tonight.status() == BaselineStatus.BASELINE_LEARNING) {
      return notCompared(tonight, ExplanationReason.STILL_LEARNING);
    }
    if (previousComparable.isEmpty()) {
      return notCompared(tonight, ExplanationReason.FIRST_COMPARISON);
    }
    BaselineAssessment previous = previousComparable.get();
    if (tonight.status() == previous.status()) {
      return compared(tonight, ExplanationReason.UNCHANGED, previous, Optional.empty());
    }

    BaselineStatus onPreviousRange = statusOnRangeOf(previous, tonight);
    // The statuses differ here, so the order of the next two checks does not change the result.
    ExplanationReason reason;
    if (onPreviousRange == tonight.status()) {
      reason = ExplanationReason.VALUE_MOVED;
    } else if (onPreviousRange == previous.status()) {
      reason = ExplanationReason.BASELINE_MOVED;
    } else {
      reason = ExplanationReason.VALUE_AND_BASELINE_MOVED;
    }
    return compared(tonight, reason, previous, Optional.of(onPreviousRange));
  }

  /**
   * Classifies tonight's value against the previous night's published range, in log space and with
   * the same rule as {@link BaselineAnalyzer}: the boundaries count as within. The range is
   * published in milliseconds, so its logarithm is taken again; the spec's numerical
   * reproducibility section explains why that round trip cannot change a golden result (cases keep
   * 1e-9 clear of boundaries).
   */
  private static BaselineStatus statusOnRangeOf(
      BaselineAssessment previous, BaselineAssessment tonight) {
    // Both nights are comparable, so tonight has a value and the previous night has a range.
    double logRmssd = Math.log(tonight.rmssdMillis().getAsDouble());
    NormalRange range = previous.normalRange().orElseThrow();
    if (logRmssd < Math.log(range.lowerMillis())) {
      return BaselineStatus.BELOW_NORMAL;
    }
    if (logRmssd > Math.log(range.upperMillis())) {
      return BaselineStatus.ABOVE_NORMAL;
    }
    return BaselineStatus.WITHIN_NORMAL;
  }

  private static boolean isComparable(BaselineStatus status) {
    return status == BaselineStatus.BELOW_NORMAL
        || status == BaselineStatus.WITHIN_NORMAL
        || status == BaselineStatus.ABOVE_NORMAL;
  }

  private static StatusExplanation notCompared(
      BaselineAssessment tonight, ExplanationReason reason) {
    return new StatusExplanation(
        tonight.date(),
        tonight.status(),
        reason,
        Optional.empty(),
        Optional.empty(),
        Optional.empty());
  }

  private static StatusExplanation compared(
      BaselineAssessment tonight,
      ExplanationReason reason,
      BaselineAssessment previous,
      Optional<BaselineStatus> statusOnPreviousBaseline) {
    return new StatusExplanation(
        tonight.date(),
        tonight.status(),
        reason,
        Optional.of(previous.date()),
        Optional.of(previous.status()),
        statusOnPreviousBaseline);
  }

  private static void requireStrictlyIncreasingDates(List<BaselineAssessment> assessments) {
    for (int i = 1; i < assessments.size(); i++) {
      LocalDate previous = assessments.get(i - 1).date();
      LocalDate current = assessments.get(i).date();
      if (!current.isAfter(previous)) {
        throw new IllegalArgumentException(
            "Assessments must be in strictly increasing date order, but "
                + current
                + " follows "
                + previous);
      }
    }
  }
}
