package io.github.overnighthrv;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.OptionalDouble;
import java.util.stream.Stream;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.function.Executable;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.MethodSource;

class BaselineAnalyzerTest {

  private static final LocalDate START = LocalDate.of(2026, 3, 1);
  private static final BaselineAnalyzer FOUR =
      BaselineAnalyzer.builder().minBaselineNights(4).build();

  /** Consecutive nights from 1 March; {@code null} means not measured. */
  private static List<NightlyRmssd> nights(Double... rmssd) {
    List<NightlyRmssd> nights = new ArrayList<>();
    for (int i = 0; i < rmssd.length; i++) {
      LocalDate date = START.plusDays(i);
      nights.add(
          rmssd[i] == null
              ? NightlyRmssd.notMeasured(date)
              : NightlyRmssd.measured(date, rmssd[i]));
    }
    return nights;
  }

  private static BaselineAssessment last(List<BaselineAssessment> assessments) {
    return assessments.get(assessments.size() - 1);
  }

  @Nested
  class Classification {

    @Test
    void workedExampleFromTheSpec() {
      BaselineAssessment tonight = last(FOUR.assess(nights(50.0, 40.0, 45.0, 60.0, 48.0)));

      assertEquals(BaselineStatus.WITHIN_NORMAL, tonight.status());
      assertEquals(4, tonight.baselineNightCount());
      NormalRange range = tonight.normalRange().orElseThrow();
      assertEquals(48.2057, range.typicalMillis(), 1e-4);
      assertEquals(40.5866, range.lowerMillis(), 1e-4);
      assertEquals(57.2551, range.upperMillis(), 1e-4);
      assertEquals(-0.00427, tonight.relativeDeviation().orElseThrow(), 1e-5);
    }

    @Test
    void lowNightIsBelowNormal() {
      BaselineAssessment tonight = last(FOUR.assess(nights(50.0, 40.0, 45.0, 60.0, 35.0)));

      assertEquals(BaselineStatus.BELOW_NORMAL, tonight.status());
      assertEquals(-0.274, tonight.relativeDeviation().orElseThrow(), 1e-3);
    }

    @Test
    void highNightIsAboveNormal() {
      BaselineAssessment tonight = last(FOUR.assess(nights(50.0, 40.0, 45.0, 60.0, 70.0)));

      assertEquals(BaselineStatus.ABOVE_NORMAL, tonight.status());
    }

    @Test
    void tonightIsNeverPartOfItsOwnBaseline() {
      // A huge outlier must not widen the range that judges it.
      BaselineAssessment tonight = last(FOUR.assess(nights(50.0, 40.0, 45.0, 60.0, 500.0)));

      assertEquals(4, tonight.baselineNightCount());
      assertEquals(BaselineStatus.ABOVE_NORMAL, tonight.status());
    }
  }

  @Nested
  class ColdStartAndMissingNights {

    @Test
    void baselineIsLearningUntilEnoughNightsAreMeasured() {
      List<BaselineAssessment> result = FOUR.assess(nights(50.0, 40.0, 45.0, 60.0, 48.0));

      assertEquals(
          List.of(0, 1, 2, 3, 4),
          result.stream().map(BaselineAssessment::baselineNightCount).toList());
      for (BaselineAssessment night : result.subList(0, 4)) {
        assertEquals(BaselineStatus.BASELINE_LEARNING, night.status());
        assertTrue(night.normalRange().isEmpty());
        assertTrue(night.relativeDeviation().isEmpty());
      }
    }

    @Test
    void missingNightReportsNoMeasurementButKeepsTheBaseline() {
      BaselineAssessment tonight = last(FOUR.assess(nights(50.0, 40.0, 45.0, 60.0, null)));

      assertEquals(BaselineStatus.NO_MEASUREMENT, tonight.status());
      assertTrue(tonight.normalRange().isPresent());
      assertTrue(tonight.relativeDeviation().isEmpty());
    }

    @Test
    void missingNightsDoNotCountTowardsTheBaseline() {
      List<BaselineAssessment> result =
          FOUR.assess(nights(50.0, null, 40.0, null, 45.0, 60.0, 48.0));

      assertEquals(4, last(result).baselineNightCount());
      assertEquals(BaselineStatus.BASELINE_LEARNING, result.get(result.size() - 2).status());
    }

    @Test
    void emptyHistoryGivesNoAssessments() {
      assertTrue(BaselineAnalyzer.withDefaults().assess(List.of()).isEmpty());
    }
  }

  @Nested
  class Window {

    @Test
    void windowReachesExactlyWindowDaysBack() {
      BaselineAnalyzer analyzer =
          BaselineAnalyzer.builder().windowDays(4).minBaselineNights(4).build();

      // 5 March: the window 1-4 March holds all four earlier nights.
      assertEquals(
          4, last(analyzer.assess(nights(50.0, 40.0, 45.0, 60.0, 48.0))).baselineNightCount());
      // 6 March: 1 March has dropped out, 5 March has come in.
      assertEquals(
          4,
          last(analyzer.assess(nights(50.0, 40.0, 45.0, 60.0, 48.0, 47.0))).baselineNightCount());
    }

    @Test
    void nightsOlderThanTheWindowAreDropped() {
      BaselineAnalyzer analyzer =
          BaselineAnalyzer.builder().windowDays(7).minBaselineNights(4).build();
      List<NightlyRmssd> history = new ArrayList<>(nights(50.0, 40.0, 45.0, 60.0));
      history.add(NightlyRmssd.measured(START.plusDays(30), 48));

      BaselineAssessment tonight = last(analyzer.assess(history));

      assertEquals(0, tonight.baselineNightCount());
      assertEquals(BaselineStatus.BASELINE_LEARNING, tonight.status());
    }
  }

  @Nested
  class Validation {

    @Test
    void rejectsDatesOutOfOrder() {
      List<NightlyRmssd> swapped =
          List.of(NightlyRmssd.measured(START.plusDays(1), 50), NightlyRmssd.measured(START, 50));

      assertThrows(IllegalArgumentException.class, () -> FOUR.assess(swapped));
    }

    @Test
    void rejectsDuplicateDates() {
      List<NightlyRmssd> duplicate =
          List.of(NightlyRmssd.measured(START, 50), NightlyRmssd.measured(START, 45));

      assertThrows(IllegalArgumentException.class, () -> FOUR.assess(duplicate));
    }

    @Test
    void rejectsNullInput() {
      assertThrows(NullPointerException.class, () -> FOUR.assess(null));
      assertThrows(
          NullPointerException.class, () -> FOUR.assess(Arrays.asList((NightlyRmssd) null)));
    }

    static Stream<Executable> invalidNights() {
      return Stream.of(
          () -> NightlyRmssd.measured(START, 0),
          () -> NightlyRmssd.measured(START, -1),
          () -> NightlyRmssd.measured(START, Double.NaN),
          () -> NightlyRmssd.measured(START, Double.POSITIVE_INFINITY));
    }

    @ParameterizedTest
    @MethodSource("invalidNights")
    void rejectsImpossibleRmssd(Executable create) {
      assertThrows(IllegalArgumentException.class, create);
    }

    @Test
    void nightFromAnRmssdResultKeepsItsValueOrItsAbsence() {
      RmssdResult withheld =
          RmssdCalculator.withDefaults()
              .calculate(ArtifactDetector.withDefaults().detect(List.of()));

      assertEquals(OptionalDouble.empty(), NightlyRmssd.of(START, withheld).rmssdMillis());
    }
  }

  @Nested
  class Configuration {

    @Test
    void defaultsMatchTheSpec() {
      BaselineAnalyzer defaults = BaselineAnalyzer.withDefaults();

      assertEquals(28, defaults.windowDays());
      assertEquals(7, defaults.minBaselineNights());
      assertEquals(1.0, defaults.normalRangeWidthSd());
      assertSame(defaults, BaselineAnalyzer.withDefaults());
    }

    static Stream<Executable> invalidConfigurations() {
      return Stream.of(
          () -> BaselineAnalyzer.builder().windowDays(0).build(),
          () -> BaselineAnalyzer.builder().minBaselineNights(1).build(),
          () -> BaselineAnalyzer.builder().windowDays(5).minBaselineNights(6).build(),
          () -> BaselineAnalyzer.builder().normalRangeWidthSd(0).build(),
          () -> BaselineAnalyzer.builder().normalRangeWidthSd(Double.NaN).build(),
          () -> BaselineAnalyzer.builder().normalRangeWidthSd(Double.POSITIVE_INFINITY).build());
    }

    @ParameterizedTest
    @MethodSource("invalidConfigurations")
    void rejectsInvalidParameters(Executable build) {
      assertThrows(IllegalArgumentException.class, build);
    }
  }

  @Nested
  class Result {

    @Test
    void assessmentsWithTheSameContentAreEqual() {
      List<NightlyRmssd> history = nights(50.0, 40.0, 45.0, 60.0, 48.0);

      List<BaselineAssessment> first = FOUR.assess(history);
      List<BaselineAssessment> second = FOUR.assess(history);

      assertEquals(first, second);
      assertEquals(first.hashCode(), second.hashCode());
    }

    @Test
    void resultListIsUnmodifiable() {
      List<BaselineAssessment> result = FOUR.assess(nights(50.0));

      assertThrows(UnsupportedOperationException.class, () -> result.remove(0));
    }
  }
}
