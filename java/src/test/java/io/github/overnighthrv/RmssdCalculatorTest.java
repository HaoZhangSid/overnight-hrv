package io.github.overnighthrv;

import static io.github.overnighthrv.BeatStatus.DEVIATES_FROM_LOCAL_MEDIAN;
import static io.github.overnighthrv.BeatStatus.NORMAL;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.OptionalDouble;
import java.util.stream.IntStream;
import java.util.stream.Stream;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.function.Executable;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.MethodSource;

class RmssdCalculatorTest {

  private static final RmssdCalculator SMALL = RmssdCalculator.builder().minValidPairs(3).build();

  private static List<RrInterval> intervals(double... millis) {
    return Arrays.stream(millis).mapToObj(RrInterval::ofMillis).toList();
  }

  /** 800, 850, 800, ...: every successive difference is ±50 ms, so RMSSD is exactly 50 ms. */
  private static List<RrInterval> alternating(int beatCount) {
    return IntStream.range(0, beatCount)
        .mapToObj(i -> RrInterval.ofMillis(i % 2 == 0 ? 800 : 850))
        .toList();
  }

  private static ArtifactDetection detected(List<RrInterval> intervals) {
    return ArtifactDetector.withDefaults().detect(intervals);
  }

  private static ArtifactDetection labelled(List<RrInterval> intervals, BeatStatus... statuses) {
    return new ArtifactDetection(intervals, List.of(statuses));
  }

  @Nested
  class Value {

    @Test
    void workedExampleFromTheSpec() {
      RmssdResult result = SMALL.calculate(detected(intervals(800, 850, 800, 1600, 850, 800, 850)));

      assertEquals(RmssdStatus.OK, result.status());
      assertEquals(50.0, result.rmssdMillis().orElseThrow());
      assertEquals(4, result.validPairCount());
      assertEquals(6, result.normalCount());
      assertEquals(7, result.intervalCount());
      assertEquals(6.0 / 7, result.normalRatio());
    }

    @Test
    void knownRmssdOfALongAlternatingSeries() {
      RmssdResult result = RmssdCalculator.withDefaults().calculate(detected(alternating(1000)));

      assertEquals(50.0, result.rmssdMillis().orElseThrow());
      assertEquals(999, result.validPairCount());
    }

    @Test
    void pairsTouchingAnArtifactAreSkippedSoTheTrueValueSurvives() {
      List<RrInterval> withMissedBeat = new ArrayList<>(alternating(1000));
      withMissedBeat.set(500, RrInterval.ofMillis(1650)); // 800 + 850 merged into one interval
      withMissedBeat.remove(501);

      RmssdResult result = RmssdCalculator.withDefaults().calculate(detected(withMissedBeat));

      assertEquals(50.0, result.rmssdMillis().orElseThrow());
      assertEquals(996, result.validPairCount());
    }
  }

  @Nested
  class DataSufficiency {

    @Test
    void emptyInputHasTooFewPairsAndZeroRatio() {
      RmssdResult result = RmssdCalculator.withDefaults().calculate(detected(List.of()));

      assertEquals(RmssdStatus.TOO_FEW_VALID_PAIRS, result.status());
      assertTrue(result.rmssdMillis().isEmpty());
      assertEquals(0.0, result.normalRatio());
    }

    @Test
    void tooFewValidPairsIsCheckedBeforeTheArtifactRatio() {
      RmssdResult result = SMALL.calculate(detected(intervals(800, 2500)));

      assertEquals(RmssdStatus.TOO_FEW_VALID_PAIRS, result.status());
    }

    @Test
    void tooManyArtifactsWithholdsTheValue() {
      // 10 intervals, 3 artifacts in a row: ratio 0.7 < 0.8, yet 5 valid pairs remain.
      ArtifactDetection detection =
          labelled(
              alternating(10),
              NORMAL,
              NORMAL,
              NORMAL,
              DEVIATES_FROM_LOCAL_MEDIAN,
              DEVIATES_FROM_LOCAL_MEDIAN,
              DEVIATES_FROM_LOCAL_MEDIAN,
              NORMAL,
              NORMAL,
              NORMAL,
              NORMAL);

      RmssdResult result = SMALL.calculate(detection);

      assertEquals(RmssdStatus.TOO_MANY_ARTIFACTS, result.status());
      assertEquals(5, result.validPairCount());
      assertTrue(result.rmssdMillis().isEmpty());
    }

    @Test
    void limitsAreInclusive() {
      // 5 intervals, 1 artifact at the end: exactly 3 valid pairs and a ratio of exactly 0.8.
      RmssdCalculator calculator =
          RmssdCalculator.builder().minValidPairs(3).minNormalRatio(0.8).build();
      ArtifactDetection detection =
          labelled(alternating(5), NORMAL, NORMAL, NORMAL, NORMAL, DEVIATES_FROM_LOCAL_MEDIAN);

      RmssdResult result = calculator.calculate(detection);

      assertEquals(3, result.validPairCount());
      assertEquals(0.8, result.normalRatio());
      assertEquals(RmssdStatus.OK, result.status());
    }
  }

  @Nested
  class Configuration {

    @Test
    void defaultsMatchTheSpec() {
      assertEquals(250, RmssdCalculator.withDefaults().minValidPairs());
      assertEquals(0.80, RmssdCalculator.withDefaults().minNormalRatio());
    }

    @Test
    void withDefaultsReturnsASharedInstance() {
      assertSame(RmssdCalculator.withDefaults(), RmssdCalculator.withDefaults());
    }

    static Stream<Executable> invalidConfigurations() {
      return Stream.of(
          () -> RmssdCalculator.builder().minValidPairs(0).build(),
          () -> RmssdCalculator.builder().minNormalRatio(-0.1).build(),
          () -> RmssdCalculator.builder().minNormalRatio(1.1).build(),
          () -> RmssdCalculator.builder().minNormalRatio(Double.NaN).build());
    }

    @ParameterizedTest
    @MethodSource("invalidConfigurations")
    void rejectsInvalidParameters(Executable build) {
      assertThrows(IllegalArgumentException.class, build);
    }

    @Test
    void rejectsNullDetection() {
      assertThrows(NullPointerException.class, () -> SMALL.calculate(null));
    }
  }

  @Nested
  class Result {

    @Test
    void resultsWithTheSameContentAreEqual() {
      ArtifactDetection detection = detected(alternating(300));

      RmssdResult first = RmssdCalculator.withDefaults().calculate(detection);
      RmssdResult second = RmssdCalculator.withDefaults().calculate(detection);

      assertEquals(first, second);
      assertEquals(first.hashCode(), second.hashCode());
    }

    @Test
    void valueIsPresentExactlyWhenStatusIsOk() {
      assertThrows(
          IllegalArgumentException.class,
          () -> new RmssdResult(RmssdStatus.OK, OptionalDouble.empty(), 0, 0, 0));
      assertThrows(
          IllegalArgumentException.class,
          () -> new RmssdResult(RmssdStatus.TOO_FEW_VALID_PAIRS, OptionalDouble.of(50), 0, 0, 0));
    }
  }
}
