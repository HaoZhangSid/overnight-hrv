package io.github.overnighthrv;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.fail;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.nio.file.Path;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.OptionalDouble;
import java.util.function.Consumer;
import java.util.stream.Stream;
import java.util.stream.StreamSupport;
import org.junit.jupiter.api.DynamicTest;

/** Reads the golden test vectors that the Python reference implementation generates. */
final class GoldenVectors {

  private GoldenVectors() {}

  /**
   * Loads a golden file and checks that it follows the spec version this implementation supports.
   *
   * @param fileName the file name inside the {@code golden/} directory
   * @param supportedSpecVersion the spec version this implementation follows
   */
  static JsonNode load(String fileName, int supportedSpecVersion) throws IOException {
    String goldenDir = System.getProperty("overnighthrv.goldenDir");
    if (goldenDir == null) {
      fail("System property overnighthrv.goldenDir is not set; run the tests through Gradle");
    }
    JsonNode vectors = new ObjectMapper().readTree(Path.of(goldenDir, fileName).toFile());
    assertEquals(supportedSpecVersion, vectors.get("spec_version").asInt(), "spec version");
    if (vectors.get("cases").isEmpty()) {
      fail(fileName + " has no cases, so its golden test would check nothing");
    }
    return vectors;
  }

  /** Turns each case of a loaded golden file into a dynamic test named after the case. */
  static Stream<DynamicTest> dynamicTests(JsonNode vectors, Consumer<JsonNode> check) {
    return StreamSupport.stream(vectors.get("cases").spliterator(), false)
        .map(
            testCase ->
                DynamicTest.dynamicTest(
                    testCase.get("name").asText(), () -> check.accept(testCase)));
  }

  static List<RrInterval> intervals(JsonNode rrMillis) {
    List<RrInterval> intervals = new ArrayList<>();
    rrMillis.forEach(value -> intervals.add(RrInterval.ofMillis(value.asDouble())));
    return intervals;
  }

  static ArtifactDetector detector(JsonNode params) {
    return ArtifactDetector.builder()
        .plausibleRangeMillis(
            params.get("min_plausible_millis").asDouble(),
            params.get("max_plausible_millis").asDouble())
        .relativeThreshold(params.get("relative_threshold").asDouble())
        .windowRadius(params.get("window_radius").asInt())
        .build();
  }

  static BaselineAnalyzer baselineAnalyzer(JsonNode params) {
    return BaselineAnalyzer.builder()
        .windowDays(params.get("window_days").asInt())
        .minBaselineNights(params.get("min_baseline_nights").asInt())
        .normalRangeWidthSd(params.get("normal_range_width_sd").asDouble())
        .build();
  }

  static List<NightlyRmssd> nights(JsonNode nights) {
    List<NightlyRmssd> result = new ArrayList<>();
    nights.forEach(
        night ->
            result.add(
                new NightlyRmssd(
                    LocalDate.parse(night.get("date").asText()),
                    optionalDouble(night.get("rmssd_millis")))));
    return result;
  }

  static OptionalDouble optionalDouble(JsonNode value) {
    return value.isNull() ? OptionalDouble.empty() : OptionalDouble.of(value.asDouble());
  }
}
