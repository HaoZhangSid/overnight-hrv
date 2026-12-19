package io.github.overnighthrv;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.fail;

import com.fasterxml.jackson.databind.JsonNode;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Stream;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.TestFactory;

/**
 * Runs every case in {@code golden/artifact-detection.json} and requires exactly the statuses the
 * Python reference implementation produced.
 */
class GoldenArtifactDetectionTest {

  @TestFactory
  Stream<DynamicTest> matchesThePythonReference() throws IOException {
    return GoldenVectors.dynamicTests(
        GoldenVectors.load("artifact-detection.json", 1), GoldenArtifactDetectionTest::check);
  }

  private static void check(JsonNode testCase) {
    List<RrInterval> intervals = GoldenVectors.intervals(testCase.get("rr_millis"));
    List<BeatStatus> expected = new ArrayList<>();
    testCase
        .get("expected_statuses")
        .forEach(status -> expected.add(BeatStatus.valueOf(status.asText())));

    List<BeatStatus> actual =
        GoldenVectors.detector(testCase.get("params")).detect(intervals).statuses();

    assertEquals(expected.size(), actual.size(), "number of statuses");
    for (int i = 0; i < expected.size(); i++) {
      if (expected.get(i) != actual.get(i)) {
        fail(
            "Interval "
                + i
                + " ("
                + intervals.get(i).millis()
                + " ms): expected "
                + expected.get(i)
                + " but was "
                + actual.get(i));
      }
    }
  }
}
