package io.github.overnighthrv;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.fail;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Stream;
import java.util.stream.StreamSupport;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.TestFactory;

/**
 * Runs every case in {@code golden/artifact-detection.json}, which the Python reference
 * implementation generated, and requires the Java library to produce identical statuses.
 */
class GoldenArtifactDetectionTest {

  private static final int SUPPORTED_SPEC_VERSION = 1;

  @TestFactory
  Stream<DynamicTest> matchesThePythonReference() throws IOException {
    JsonNode vectors = new ObjectMapper().readTree(goldenFile("artifact-detection.json").toFile());
    assertEquals(SUPPORTED_SPEC_VERSION, vectors.get("spec_version").asInt(), "spec version");

    return StreamSupport.stream(vectors.get("cases").spliterator(), false)
        .map(
            testCase ->
                DynamicTest.dynamicTest(testCase.get("name").asText(), () -> run(testCase)));
  }

  private static void run(JsonNode testCase) {
    ArtifactDetector detector = detectorFor(testCase.get("params"));
    List<RrInterval> intervals = new ArrayList<>();
    testCase
        .get("rr_millis")
        .forEach(value -> intervals.add(RrInterval.ofMillis(value.asDouble())));
    List<BeatStatus> expected = new ArrayList<>();
    testCase
        .get("expected_statuses")
        .forEach(status -> expected.add(BeatStatus.valueOf(status.asText())));

    List<BeatStatus> actual = detector.detect(intervals).statuses();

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

  private static ArtifactDetector detectorFor(JsonNode params) {
    return ArtifactDetector.builder()
        .plausibleRangeMillis(
            params.get("min_plausible_millis").asDouble(),
            params.get("max_plausible_millis").asDouble())
        .relativeThreshold(params.get("relative_threshold").asDouble())
        .windowRadius(params.get("window_radius").asInt())
        .build();
  }

  private static Path goldenFile(String name) {
    String goldenDir = System.getProperty("overnighthrv.goldenDir");
    if (goldenDir == null) {
      fail("System property overnighthrv.goldenDir is not set; run the tests through Gradle");
    }
    return Path.of(goldenDir, name);
  }
}
