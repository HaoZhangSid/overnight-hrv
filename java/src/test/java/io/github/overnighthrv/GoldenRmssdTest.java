package io.github.overnighthrv;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.databind.JsonNode;
import java.io.IOException;
import java.util.stream.Stream;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.TestFactory;

/**
 * Runs every case in {@code golden/rmssd.json} end to end, artifact detection followed by RMSSD.
 * Statuses and counts must match the Python reference exactly; the RMSSD value within the file's
 * relative tolerance, because the two implementations sum in a different order.
 */
class GoldenRmssdTest {

  @TestFactory
  Stream<DynamicTest> matchesThePythonReference() throws IOException {
    JsonNode vectors = GoldenVectors.load("rmssd.json", 1);
    double relativeTolerance = vectors.get("rmssd_relative_tolerance").asDouble();
    return GoldenVectors.dynamicTests(vectors, testCase -> check(testCase, relativeTolerance));
  }

  private static void check(JsonNode testCase, double relativeTolerance) {
    ArtifactDetection detection =
        GoldenVectors.detector(testCase.get("detection_params"))
            .detect(GoldenVectors.intervals(testCase.get("rr_millis")));
    JsonNode params = testCase.get("rmssd_params");
    RmssdCalculator calculator =
        RmssdCalculator.builder()
            .minValidPairs(params.get("min_valid_pairs").asInt())
            .minNormalRatio(params.get("min_normal_ratio").asDouble())
            .build();

    RmssdResult actual = calculator.calculate(detection);

    JsonNode expected = testCase.get("expected");
    assertEquals(RmssdStatus.valueOf(expected.get("status").asText()), actual.status(), "status");
    assertEquals(expected.get("interval_count").asInt(), actual.intervalCount(), "interval count");
    assertEquals(expected.get("normal_count").asInt(), actual.normalCount(), "normal count");
    assertEquals(expected.get("normal_ratio").asDouble(), actual.normalRatio(), "normal ratio");
    assertEquals(
        expected.get("valid_pair_count").asInt(), actual.validPairCount(), "valid pair count");

    JsonNode expectedRmssd = expected.get("rmssd_millis");
    if (expectedRmssd.isNull()) {
      assertTrue(actual.rmssdMillis().isEmpty(), "RMSSD should be withheld");
    } else {
      double expectedValue = expectedRmssd.asDouble();
      assertEquals(
          expectedValue,
          actual.rmssdMillis().orElseThrow(),
          Math.abs(expectedValue) * relativeTolerance,
          "RMSSD in milliseconds");
    }
  }
}
