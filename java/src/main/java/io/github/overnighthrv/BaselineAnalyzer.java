package io.github.overnighthrv;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/**
 * Compares each night's RMSSD with the same person's recent normal.
 *
 * <p>Resting RMSSD differs several-fold between healthy people, so one night's value says little on
 * its own. For every night this class builds a baseline from the measured nights in the preceding
 * window, never including the night itself, and reports whether the night is below, within or above
 * the person's normal range. Statistics are computed on ln(RMSSD), because RMSSD is right-skewed
 * and its changes are proportional. The algorithm is specified in {@code
 * docs/spec/personal-baseline.md}.
 *
 * <p>Example:
 *
 * <pre>{@code
 * List<BaselineAssessment> assessments = BaselineAnalyzer.withDefaults().assess(nights);
 * BaselineAssessment tonight = assessments.get(assessments.size() - 1);
 * if (tonight.status() == BaselineStatus.BELOW_NORMAL) {
 *   warn(tonight.relativeDeviation().getAsDouble());
 * }
 * }</pre>
 *
 * <p>Instances are immutable and thread-safe.
 *
 * @since 0.1.0
 */
public final class BaselineAnalyzer {

  private static final BaselineAnalyzer DEFAULTS = builder().build();

  private final int windowDays;
  private final int minBaselineNights;
  private final double normalRangeWidthSd;

  private BaselineAnalyzer(Builder builder) {
    this.windowDays = builder.windowDays;
    this.minBaselineNights = builder.minBaselineNights;
    this.normalRangeWidthSd = builder.normalRangeWidthSd;
  }

  /**
   * Returns an analyzer with the default parameters: a 28-day window, at least 7 measured nights,
   * and a normal range of plus or minus 1 standard deviation.
   *
   * @return the default analyzer
   */
  public static BaselineAnalyzer withDefaults() {
    return DEFAULTS;
  }

  /**
   * Returns a builder initialised with the default parameters.
   *
   * @return a new builder
   */
  public static Builder builder() {
    return new Builder();
  }

  /**
   * Assesses every night against the baseline built from the nights before it.
   *
   * @param nights the nights in strictly increasing date order; gaps between dates are allowed
   * @return one assessment per night, in the same order; unmodifiable
   * @throws NullPointerException if {@code nights} or any of its elements is {@code null}
   * @throws IllegalArgumentException if the dates are not strictly increasing
   */
  public List<BaselineAssessment> assess(List<NightlyRmssd> nights) {
    List<NightlyRmssd> input = List.copyOf(nights); // also rejects null elements
    requireStrictlyIncreasingDates(input);
    List<BaselineAssessment> assessments = new ArrayList<>(input.size());
    for (int index = 0; index < input.size(); index++) {
      assessments.add(assess(input, index));
    }
    return List.copyOf(assessments);
  }

  private BaselineAssessment assess(List<NightlyRmssd> nights, int index) {
    NightlyRmssd night = nights.get(index);
    double[] windowLogs = logsOfMeasuredNightsInWindow(nights, index);
    Optional<LogBaseline> baseline =
        windowLogs.length >= minBaselineNights
            ? Optional.of(LogBaseline.of(windowLogs, normalRangeWidthSd))
            : Optional.empty();

    BaselineStatus status;
    if (night.rmssdMillis().isEmpty()) {
      status = BaselineStatus.NO_MEASUREMENT;
    } else if (baseline.isEmpty()) {
      status = BaselineStatus.BASELINE_LEARNING;
    } else {
      status = baseline.get().classify(Math.log(night.rmssdMillis().getAsDouble()));
    }
    return new BaselineAssessment(
        night, status, windowLogs.length, baseline.map(LogBaseline::toNormalRange));
  }

  /** Dates are strictly increasing, so the window is a run of nights directly before the index. */
  private double[] logsOfMeasuredNightsInWindow(List<NightlyRmssd> nights, int index) {
    LocalDate windowStart = nights.get(index).date().minusDays(windowDays);
    List<Double> logs = new ArrayList<>();
    for (int earlier = index - 1;
        earlier >= 0 && !nights.get(earlier).date().isBefore(windowStart);
        earlier--) {
      nights.get(earlier).rmssdMillis().ifPresent(rmssd -> logs.add(Math.log(rmssd)));
    }
    return logs.stream().mapToDouble(Double::doubleValue).toArray();
  }

  private static void requireStrictlyIncreasingDates(List<NightlyRmssd> nights) {
    for (int i = 1; i < nights.size(); i++) {
      LocalDate previous = nights.get(i - 1).date();
      LocalDate current = nights.get(i).date();
      if (!current.isAfter(previous)) {
        throw new IllegalArgumentException(
            "Nights must be in strictly increasing date order, but "
                + current
                + " follows "
                + previous);
      }
    }
  }

  /**
   * Returns the length of the baseline window.
   *
   * @return the number of days before a night whose measurements form its baseline
   */
  public int windowDays() {
    return windowDays;
  }

  /**
   * Returns the number of measured nights needed before nights are compared with the baseline.
   *
   * @return the minimum number of baseline nights
   */
  public int minBaselineNights() {
    return minBaselineNights;
  }

  /**
   * Returns the half-width of the normal range.
   *
   * @return the half-width in standard deviations of ln(RMSSD)
   */
  public double normalRangeWidthSd() {
    return normalRangeWidthSd;
  }

  @Override
  public String toString() {
    return "BaselineAnalyzer[windowDays="
        + windowDays
        + ", minBaselineNights="
        + minBaselineNights
        + ", normalRangeWidthSd="
        + normalRangeWidthSd
        + "]";
  }

  /** The baseline in log space, where the comparison happens. */
  private record LogBaseline(double mean, double lower, double upper) {

    static LogBaseline of(double[] logs, double widthSd) {
      double sum = 0;
      for (double log : logs) {
        sum += log;
      }
      double mean = sum / logs.length;
      double sumOfSquares = 0;
      for (double log : logs) {
        sumOfSquares += (log - mean) * (log - mean);
      }
      double sd = Math.sqrt(sumOfSquares / (logs.length - 1)); // sample standard deviation
      return new LogBaseline(mean, mean - widthSd * sd, mean + widthSd * sd);
    }

    BaselineStatus classify(double logRmssd) {
      if (logRmssd < lower) {
        return BaselineStatus.BELOW_NORMAL;
      }
      if (logRmssd > upper) {
        return BaselineStatus.ABOVE_NORMAL;
      }
      return BaselineStatus.WITHIN_NORMAL;
    }

    NormalRange toNormalRange() {
      return new NormalRange(Math.exp(mean), Math.exp(lower), Math.exp(upper));
    }
  }

  /**
   * Configures a {@link BaselineAnalyzer}. Every parameter starts at its default value.
   *
   * <p>Builders are not thread-safe.
   *
   * @since 0.1.0
   */
  public static final class Builder {

    private int windowDays = 28; // four weeks: smooths daily noise, still follows fitness changes
    private int minBaselineNights = 7; // one week of data before any comparison is shown
    private double normalRangeWidthSd = 1.0; // about two thirds of ordinary nights fall inside

    private Builder() {}

    /**
     * Sets the length of the baseline window.
     *
     * @param windowDays the number of days before a night whose measurements form its baseline; at
     *     least 1; default 28
     * @return this builder
     */
    public Builder windowDays(int windowDays) {
      this.windowDays = windowDays;
      return this;
    }

    /**
     * Sets the number of measured nights needed before nights are compared with the baseline.
     *
     * @param minBaselineNights the minimum, inclusive; at least 2, since a standard deviation needs
     *     two values, and at most the window length; default 7
     * @return this builder
     */
    public Builder minBaselineNights(int minBaselineNights) {
      this.minBaselineNights = minBaselineNights;
      return this;
    }

    /**
     * Sets the half-width of the normal range.
     *
     * @param normalRangeWidthSd the half-width in standard deviations of ln(RMSSD); finite and
     *     greater than zero; default 1.0
     * @return this builder
     */
    public Builder normalRangeWidthSd(double normalRangeWidthSd) {
      this.normalRangeWidthSd = normalRangeWidthSd;
      return this;
    }

    /**
     * Creates the analyzer.
     *
     * @return a new analyzer with this builder's parameters
     * @throws IllegalArgumentException if a parameter is outside its documented range
     */
    public BaselineAnalyzer build() {
      if (windowDays < 1) {
        throw new IllegalArgumentException("Window must be at least 1 day, but was " + windowDays);
      }
      if (minBaselineNights < 2) {
        throw new IllegalArgumentException(
            "At least 2 baseline nights are needed for a standard deviation, but was "
                + minBaselineNights);
      }
      if (minBaselineNights > windowDays) {
        throw new IllegalArgumentException(
            "Minimum baseline nights ("
                + minBaselineNights
                + ") cannot exceed the window length ("
                + windowDays
                + " days)");
      }
      if (!(normalRangeWidthSd > 0 && Double.isFinite(normalRangeWidthSd))) {
        throw new IllegalArgumentException(
            "Normal range width must be a finite number greater than zero, but was "
                + normalRangeWidthSd);
      }
      return new BaselineAnalyzer(this);
    }
  }
}
