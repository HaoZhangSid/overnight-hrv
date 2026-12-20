package io.github.overnighthrv;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;

class StatusExplainerTest {

  private static final LocalDate START = LocalDate.of(2027, 3, 1);
  private static final BaselineAnalyzer FOUR =
      BaselineAnalyzer.builder().minBaselineNights(4).build();

  /** The spec's first four nights: they give 5 March a range of 40.59 - 57.26 ms. */
  private static final Double[] LEARNING = {50.0, 40.0, 45.0, 60.0};

  /** Consecutive nights from 1 March; {@code null} means not measured. */
  private static List<NightlyRmssd> nights(LocalDate first, Double... rmssd) {
    List<NightlyRmssd> nights = new ArrayList<>();
    for (int i = 0; i < rmssd.length; i++) {
      LocalDate date = first.plusDays(i);
      nights.add(
          rmssd[i] == null
              ? NightlyRmssd.notMeasured(date)
              : NightlyRmssd.measured(date, rmssd[i]));
    }
    return nights;
  }

  /** The spec's four learning nights followed by the given nights. */
  private static List<StatusExplanation> afterLearning(BaselineAnalyzer analyzer, Double... rmssd) {
    List<NightlyRmssd> history = nights(START, LEARNING);
    history.addAll(nights(START.plusDays(LEARNING.length), rmssd));
    return StatusExplainer.explain(analyzer.assess(history));
  }

  private static List<StatusExplanation> afterLearning(Double... rmssd) {
    return afterLearning(FOUR, rmssd);
  }

  private static StatusExplanation lastAfterLearning(Double... rmssd) {
    List<StatusExplanation> explanations = afterLearning(rmssd);
    return explanations.get(explanations.size() - 1);
  }

  private static List<ExplanationReason> reasons(List<StatusExplanation> explanations) {
    return explanations.stream().map(StatusExplanation::reason).toList();
  }

  private static StatusExplanation compared(
      int day,
      ExplanationReason reason,
      int comparedWithDay,
      BaselineStatus previousStatus,
      Optional<BaselineStatus> statusOnPreviousBaseline) {
    return new StatusExplanation(
        LocalDate.of(2027, 3, day),
        reason,
        Optional.of(LocalDate.of(2027, 3, comparedWithDay)),
        Optional.of(previousStatus),
        statusOnPreviousBaseline);
  }

  @Test
  void workedExampleFromTheSpec() {
    List<StatusExplanation> result = afterLearning(35.0, 38.0, null, 33.0, 44.0);

    List<ExplanationReason> expected =
        new ArrayList<>(Collections.nCopies(4, ExplanationReason.STILL_LEARNING));
    expected.addAll(
        List.of(
            ExplanationReason.FIRST_COMPARISON,
            ExplanationReason.BASELINE_MOVED,
            ExplanationReason.NOT_MEASURED,
            ExplanationReason.VALUE_MOVED,
            ExplanationReason.VALUE_MOVED));
    assertEquals(expected, reasons(result));
    assertEquals(
        compared(
            6,
            ExplanationReason.BASELINE_MOVED,
            5,
            BaselineStatus.BELOW_NORMAL,
            Optional.of(BaselineStatus.BELOW_NORMAL)),
        result.get(5));
    assertEquals(
        compared(
            8,
            ExplanationReason.VALUE_MOVED,
            6,
            BaselineStatus.WITHIN_NORMAL,
            Optional.of(BaselineStatus.BELOW_NORMAL)),
        result.get(7));
    assertEquals(
        compared(
            9,
            ExplanationReason.VALUE_MOVED,
            8,
            BaselineStatus.BELOW_NORMAL,
            Optional.of(BaselineStatus.WITHIN_NORMAL)),
        result.get(8));
  }

  @Nested
  class Reasons {

    @Test
    void missingNightIsNotMeasured() {
      assertEquals(ExplanationReason.NOT_MEASURED, lastAfterLearning((Double) null).reason());
    }

    @Test
    void allNightsUnmeasuredAreNotMeasured() {
      List<StatusExplanation> result =
          StatusExplainer.explain(FOUR.assess(nights(START, null, null, null)));

      assertEquals(Collections.nCopies(3, ExplanationReason.NOT_MEASURED), reasons(result));
    }

    @Test
    void nightBeforeTheBaselineIsEstablishedIsStillLearning() {
      List<StatusExplanation> result =
          StatusExplainer.explain(FOUR.assess(nights(START, 50.0, 40.0, 45.0)));

      assertEquals(Collections.nCopies(3, ExplanationReason.STILL_LEARNING), reasons(result));
    }

    @Test
    void firstComparedNightHasNothingToCompareWith() {
      assertEquals(ExplanationReason.FIRST_COMPARISON, lastAfterLearning(48.0).reason());
    }

    @Test
    void sameStatusAsThePreviousComparableNightIsUnchanged() {
      assertEquals(
          compared(
              6, ExplanationReason.UNCHANGED, 5, BaselineStatus.WITHIN_NORMAL, Optional.empty()),
          lastAfterLearning(48.0, 49.0));
    }

    @Test
    void statusExplainedByTonightsValueAloneIsValueMoved() {
      // 5 March is within normal; 30 ms is below both the old and the new range.
      StatusExplanation tonight = lastAfterLearning(48.0, 30.0);

      assertEquals(ExplanationReason.VALUE_MOVED, tonight.reason());
      assertEquals(Optional.of(BaselineStatus.BELOW_NORMAL), tonight.statusOnPreviousBaseline());
    }

    @Test
    void statusExplainedByTheRangeAloneIsBaselineMoved() {
      // 58 ms on 5 March is above normal and raises the 6 March range to 42.18 - 59.32 ms.
      StatusExplanation tonight = lastAfterLearning(58.0, 58.0);

      assertEquals(ExplanationReason.BASELINE_MOVED, tonight.reason());
      assertEquals(Optional.of(BaselineStatus.ABOVE_NORMAL), tonight.statusOnPreviousBaseline());
    }

    @Test
    void valueOnTheFarSideOfTheOldRangeIsValueAndBaselineMoved() {
      // 5 March is below normal. 56.5 ms is above the new range (36.78 - 55.59 ms) but within the
      // old one (40.59 - 57.26 ms), so neither the value nor the range alone explains the change.
      assertEquals(
          compared(
              6,
              ExplanationReason.VALUE_AND_BASELINE_MOVED,
              5,
              BaselineStatus.BELOW_NORMAL,
              Optional.of(BaselineStatus.WITHIN_NORMAL)),
          lastAfterLearning(35.0, 56.5));
    }

    @Test
    void belowToWithinCanBeValueAndBaselineMoved() {
      // 5 March (26 ms) is below normal and widens the range to 31.13 - 58.31 ms. 58 ms is within
      // the new range but above the old one (40.59 - 57.26 ms).
      StatusExplanation tonight = lastAfterLearning(26.0, 58.0);

      assertEquals(ExplanationReason.VALUE_AND_BASELINE_MOVED, tonight.reason());
      assertEquals(Optional.of(BaselineStatus.BELOW_NORMAL), tonight.previousStatus());
      assertEquals(Optional.of(BaselineStatus.ABOVE_NORMAL), tonight.statusOnPreviousBaseline());
    }

    @Test
    void narrowerNormalRangeCanChangeTheReason() {
      BaselineAnalyzer narrow =
          BaselineAnalyzer.builder().minBaselineNights(4).normalRangeWidthSd(0.5).build();

      assertEquals(ExplanationReason.UNCHANGED, lastAfterLearning(44.0, 48.0).reason());
      // With half the width, 44 ms on 5 March is below 44.23 ms, so 48 ms tonight is a change.
      List<StatusExplanation> narrowResult = afterLearning(narrow, 44.0, 48.0);
      assertEquals(ExplanationReason.VALUE_MOVED, narrowResult.get(5).reason());
    }
  }

  @Nested
  class PreviousComparableNight {

    @Test
    void unmeasuredNightsAreSkipped() {
      StatusExplanation tonight = lastAfterLearning(35.0, null, null, 33.0);

      assertEquals(ExplanationReason.UNCHANGED, tonight.reason());
      assertEquals(Optional.of(LocalDate.of(2027, 3, 5)), tonight.comparedWithDate());
    }

    /** The spec's first five nights, then a 25-day gap, then the given nights. */
    private List<StatusExplanation> afterLongGap(Double... rmssdAfterGap) {
      List<NightlyRmssd> history = nights(START, 50.0, 40.0, 45.0, 60.0, 35.0);
      history.addAll(nights(START.plusDays(30), rmssdAfterGap));
      return StatusExplainer.explain(FOUR.assess(history));
    }

    @Test
    void learningNightStartsTheComparisonOver() {
      // After the gap the 28-day window holds fewer than four measured nights, so the baseline is
      // learning again for four nights. The next night is not compared with 5 March.
      List<StatusExplanation> result = afterLongGap(45.0, 50.0, 40.0, 55.0, 33.0);

      assertEquals(
          Collections.nCopies(4, ExplanationReason.STILL_LEARNING), reasons(result.subList(5, 9)));
      assertEquals(ExplanationReason.FIRST_COMPARISON, result.get(9).reason());
      assertEquals(Optional.empty(), result.get(9).comparedWithDate());
    }

    @Test
    void isNeverOlderThanTheWindow() {
      List<StatusExplanation> compared =
          afterLongGap(45.0, 50.0, 40.0, 55.0, 33.0, null, 47.0, 60.0).stream()
              .filter(explanation -> explanation.comparedWithDate().isPresent())
              .toList();

      assertFalse(compared.isEmpty());
      for (StatusExplanation explanation : compared) {
        long age =
            ChronoUnit.DAYS.between(explanation.comparedWithDate().get(), explanation.date());
        assertTrue(age <= FOUR.windowDays(), explanation + " is compared with an old night");
      }
    }
  }

  @Nested
  class Fields {

    @Test
    void onlyComparedNightsCarryAComparedNight() {
      List<StatusExplanation> result = afterLearning(48.0, null, 49.0);

      for (StatusExplanation explanation : result.subList(0, 6)) {
        assertEquals(Optional.empty(), explanation.comparedWithDate(), explanation.toString());
        assertEquals(Optional.empty(), explanation.previousStatus(), explanation.toString());
        assertEquals(
            Optional.empty(), explanation.statusOnPreviousBaseline(), explanation.toString());
      }
      assertTrue(result.get(6).comparedWithDate().isPresent());
      assertTrue(result.get(6).previousStatus().isPresent());
    }

    @Test
    void everyAssessmentGetsOneExplanationWithItsDate() {
      List<StatusExplanation> result = afterLearning(35.0, 38.0);

      for (int i = 0; i < result.size(); i++) {
        assertEquals(START.plusDays(i), result.get(i).date());
      }
      assertEquals(6, result.size());
    }

    @Test
    void emptyInputGivesNoExplanations() {
      assertEquals(List.of(), StatusExplainer.explain(List.of()));
    }

    @Test
    void resultIsUnmodifiable() {
      List<StatusExplanation> result = afterLearning(48.0);

      assertThrows(UnsupportedOperationException.class, () -> result.remove(0));
    }

    @Test
    void explanationRejectsNullFields() {
      assertThrows(
          NullPointerException.class,
          () ->
              new StatusExplanation(
                  START, null, Optional.empty(), Optional.empty(), Optional.empty()));
    }
  }

  @Nested
  class Validation {

    @Test
    void rejectsDatesOutOfOrder() {
      List<BaselineAssessment> assessments = FOUR.assess(nights(START, LEARNING));
      List<BaselineAssessment> swapped = List.of(assessments.get(1), assessments.get(0));

      IllegalArgumentException thrown =
          assertThrows(IllegalArgumentException.class, () -> StatusExplainer.explain(swapped));
      assertTrue(thrown.getMessage().contains("strictly increasing"), thrown.getMessage());
    }

    @Test
    void rejectsDuplicateDates() {
      BaselineAssessment night = FOUR.assess(nights(START, 50.0)).get(0);

      assertThrows(
          IllegalArgumentException.class, () -> StatusExplainer.explain(List.of(night, night)));
    }

    @Test
    void rejectsNullInput() {
      assertThrows(NullPointerException.class, () -> StatusExplainer.explain(null));
      assertThrows(
          NullPointerException.class,
          () -> StatusExplainer.explain(Arrays.asList((BaselineAssessment) null)));
    }
  }
}
