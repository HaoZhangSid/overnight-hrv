package io.github.overnighthrv;

import static io.github.overnighthrv.BeatStatus.DEVIATES_FROM_LOCAL_MEDIAN;
import static io.github.overnighthrv.BeatStatus.NORMAL;
import static io.github.overnighthrv.BeatStatus.OUT_OF_RANGE;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.stream.Stream;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.function.Executable;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.MethodSource;

class ArtifactDetectorTest {

  private final ArtifactDetector detector = ArtifactDetector.withDefaults();

  private static List<RrInterval> intervals(double... millis) {
    return Arrays.stream(millis).mapToObj(RrInterval::ofMillis).toList();
  }

  private List<BeatStatus> statusesOf(double... millis) {
    return detector.detect(intervals(millis)).statuses();
  }

  @Nested
  class Detection {

    @Test
    void workedExampleFromTheSpec() {
      assertEquals(
          List.of(NORMAL, NORMAL, DEVIATES_FROM_LOCAL_MEDIAN, NORMAL, NORMAL, OUT_OF_RANGE, NORMAL),
          statusesOf(800, 810, 1600, 790, 805, 2500, 820));
    }

    @Test
    void emptyInputGivesAnEmptyResult() {
      ArtifactDetection result = detector.detect(List.of());

      assertEquals(0, result.size());
      assertEquals(0, result.artifactCount());
    }

    @Test
    void singleIntervalHasNoContextSoOnlyTheRangeCheckApplies() {
      assertEquals(List.of(NORMAL), statusesOf(800));
      assertEquals(List.of(OUT_OF_RANGE), statusesOf(250));
    }

    @Test
    void rangeBoundsAreInclusive() {
      assertEquals(List.of(NORMAL, NORMAL, NORMAL), statusesOf(300, 300, 300));
      assertEquals(List.of(NORMAL, NORMAL, NORMAL), statusesOf(2000, 2000, 2000));
      assertEquals(List.of(OUT_OF_RANGE, OUT_OF_RANGE), statusesOf(299.999, 2000.001));
    }

    @Test
    void deviationOfExactlyTheThresholdIsNormal() {
      // Neighbour median is 1000, so the limit is 200: 1200 is on the line, 1201 is over it.
      assertEquals(List.of(NORMAL, NORMAL, NORMAL), statusesOf(1000, 1200, 1000));
      assertEquals(
          List.of(NORMAL, DEVIATES_FROM_LOCAL_MEDIAN, NORMAL), statusesOf(1000, 1201, 1000));
    }

    @Test
    void outOfRangeNeighboursAreIgnoredByTheLocalMedian() {
      assertEquals(List.of(OUT_OF_RANGE, NORMAL, OUT_OF_RANGE), statusesOf(250, 900, 250));
    }

    @Test
    void customParametersChangeTheResult() {
      ArtifactDetector strict = ArtifactDetector.builder().relativeThreshold(0.05).build();

      assertEquals(
          List.of(NORMAL, DEVIATES_FROM_LOCAL_MEDIAN, NORMAL),
          strict.detect(intervals(1000, 1100, 1000)).statuses());
    }
  }

  @Nested
  class Result {

    @Test
    void countsArtifactsAndNormalIntervals() {
      ArtifactDetection result = detector.detect(intervals(800, 810, 1600, 790, 805, 2500, 820));

      assertEquals(7, result.size());
      assertEquals(2, result.artifactCount());
      assertEquals(5, result.normalCount());
    }

    @Test
    void keepsTheInputIntervalsInOrder() {
      List<RrInterval> input = intervals(800, 2500, 820);

      assertEquals(input, detector.detect(input).intervals());
    }

    @Test
    void isNotAffectedByLaterChangesToTheInputList() {
      List<RrInterval> input = new ArrayList<>(intervals(800, 810));
      ArtifactDetection result = detector.detect(input);

      input.add(RrInterval.ofMillis(820));

      assertEquals(2, result.size());
    }

    @Test
    void listsAreUnmodifiable() {
      ArtifactDetection result = detector.detect(intervals(800, 810));

      assertThrows(UnsupportedOperationException.class, () -> result.statuses().clear());
      assertThrows(UnsupportedOperationException.class, () -> result.intervals().clear());
    }

    @Test
    void resultsWithTheSameContentAreEqual() {
      List<RrInterval> input = intervals(800, 2500, 820);

      assertEquals(detector.detect(input), detector.detect(input));
      assertEquals(detector.detect(input).hashCode(), detector.detect(input).hashCode());
    }
  }

  @Nested
  class Configuration {

    @Test
    void defaultsMatchTheSpec() {
      assertEquals(300.0, detector.minPlausibleMillis());
      assertEquals(2000.0, detector.maxPlausibleMillis());
      assertEquals(0.20, detector.relativeThreshold());
      assertEquals(5, detector.windowRadius());
    }

    @Test
    void withDefaultsReturnsASharedInstance() {
      assertSame(ArtifactDetector.withDefaults(), ArtifactDetector.withDefaults());
    }

    @Test
    void builderAppliesEveryParameter() {
      ArtifactDetector custom =
          ArtifactDetector.builder()
              .plausibleRangeMillis(400, 1500)
              .relativeThreshold(0.1)
              .windowRadius(3)
              .build();

      assertEquals(400.0, custom.minPlausibleMillis());
      assertEquals(1500.0, custom.maxPlausibleMillis());
      assertEquals(0.1, custom.relativeThreshold());
      assertEquals(3, custom.windowRadius());
    }

    static Stream<Executable> invalidConfigurations() {
      return Stream.of(
          () -> ArtifactDetector.builder().plausibleRangeMillis(0, 2000).build(),
          () -> ArtifactDetector.builder().plausibleRangeMillis(2000, 300).build(),
          () ->
              ArtifactDetector.builder()
                  .plausibleRangeMillis(300, Double.POSITIVE_INFINITY)
                  .build(),
          () -> ArtifactDetector.builder().plausibleRangeMillis(Double.NaN, 2000).build(),
          () -> ArtifactDetector.builder().relativeThreshold(0).build(),
          () -> ArtifactDetector.builder().relativeThreshold(Double.NaN).build(),
          () -> ArtifactDetector.builder().relativeThreshold(Double.POSITIVE_INFINITY).build(),
          () -> ArtifactDetector.builder().windowRadius(0).build());
    }

    @ParameterizedTest
    @MethodSource("invalidConfigurations")
    void rejectsInvalidParameters(Executable build) {
      assertThrows(IllegalArgumentException.class, build);
    }
  }

  @Nested
  class NullHandling {

    @Test
    void rejectsNullList() {
      assertThrows(NullPointerException.class, () -> detector.detect(null));
    }

    @Test
    void rejectsNullElement() {
      List<RrInterval> withNull = Arrays.asList(RrInterval.ofMillis(800), null);

      assertThrows(NullPointerException.class, () -> detector.detect(withNull));
    }
  }
}
