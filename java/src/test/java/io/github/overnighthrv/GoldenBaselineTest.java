package io.github.overnighthrv;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.databind.JsonNode;
import java.io.IOException;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.OptionalDouble;
import java.util.stream.Stream;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.TestFactory;

/**
 * Runs every case in {@code golden/baseline.json}. Statuses, dates and counts must match the Python
 * reference exactly; values derived through log and exp within the file's relative tolerance,
 * because math libraries may differ in the last bit.
 */
class GoldenBaselineTest {

  @TestFactory
  Stream<DynamicTest> matchesThePythonReference() throws IOException {
    JsonNode vectors = GoldenVectors.load("baseline.json", 1);
    double relativeTolerance = vectors.get("relative_tolerance").asDouble();
    return GoldenVectors.dynamicTests(vectors, testCase -> check(testCase, relativeTolerance));
  }

  private static void check(JsonNode testCase, double relativeTolerance) {
    JsonNode params = testCase.get("params");
    BaselineAnalyzer analyzer =
        BaselineAnalyzer.builder()
            .windowDays(params.get("window_days").asInt())
            .minBaselineNights(params.get("min_baseline_nights").asInt())
            .normalRangeWidthSd(params.get("normal_range_width_sd").asDouble())
            .build();
    List<NightlyRmssd> nights = new ArrayList<>();
    testCase
        .get("nights")
        .forEach(
            night ->
                nights.add(
                    new NightlyRmssd(
                        LocalDate.parse(night.get("date").asText()),
                        optional(night.get("rmssd_millis")))));

    List<BaselineAssessment> actual = analyzer.assess(nights);

    JsonNode expected = testCase.get("expected");
    assertEquals(expected.size(), actual.size(), "number of assessments");
    for (int i = 0; i < expected.size(); i++) {
      checkNight(expected.get(i), actual.get(i), relativeTolerance);
    }
  }

  private static void checkNight(
      JsonNode expected, BaselineAssessment actual, double relativeTolerance) {
    String night = "night " + expected.get("date").asText() + ": ";
    assertEquals(LocalDate.parse(expected.get("date").asText()), actual.date(), night + "date");
    assertEquals(
        BaselineStatus.valueOf(expected.get("status").asText()), actual.status(), night + "status");
    assertEquals(
        expected.get("baseline_night_count").asInt(),
        actual.baselineNightCount(),
        night + "baseline night count");

    OptionalDouble typical = OptionalDouble.empty();
    OptionalDouble lower = OptionalDouble.empty();
    OptionalDouble upper = OptionalDouble.empty();
    if (actual.normalRange().isPresent()) {
      NormalRange range = actual.normalRange().get();
      typical = OptionalDouble.of(range.typicalMillis());
      lower = OptionalDouble.of(range.lowerMillis());
      upper = OptionalDouble.of(range.upperMillis());
    }
    assertClose(expected.get("typical_millis"), typical, relativeTolerance, night + "typical");
    assertClose(expected.get("lower_millis"), lower, relativeTolerance, night + "lower");
    assertClose(expected.get("upper_millis"), upper, relativeTolerance, night + "upper");
    assertClose(
        expected.get("relative_deviation"),
        actual.relativeDeviation(),
        relativeTolerance,
        night + "relative deviation");
  }

  private static OptionalDouble optional(JsonNode value) {
    return value.isNull() ? OptionalDouble.empty() : OptionalDouble.of(value.asDouble());
  }

  private static void assertClose(
      JsonNode expected, OptionalDouble actual, double relativeTolerance, String what) {
    if (expected.isNull()) {
      assertTrue(actual.isEmpty(), what + " should be absent");
      return;
    }
    double expectedValue = expected.asDouble();
    assertTrue(actual.isPresent(), what + " should be present");
    assertEquals(
        expectedValue, actual.getAsDouble(), Math.abs(expectedValue) * relativeTolerance, what);
  }
}
