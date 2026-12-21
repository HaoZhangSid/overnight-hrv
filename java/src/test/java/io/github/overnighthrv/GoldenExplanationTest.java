package io.github.overnighthrv;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.databind.JsonNode;
import java.io.IOException;
import java.time.LocalDate;
import java.util.EnumMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Stream;
import java.util.stream.StreamSupport;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestFactory;

/**
 * Runs every case in {@code golden/explanation.json}. Statuses, reasons and dates are exact
 * strings, so every field must match the Python reference exactly.
 */
class GoldenExplanationTest {

  private static final Set<String> NIGHT_FIELDS =
      Set.of(
          "date",
          "status",
          "reason",
          "compared_with_date",
          "previous_status",
          "status_on_previous_baseline");

  @TestFactory
  Stream<DynamicTest> matchesThePythonReference() throws IOException {
    JsonNode vectors = load();
    return GoldenVectors.dynamicTests(vectors, GoldenExplanationTest::check);
  }

  @Test
  void containsTheWorkedExampleFromTheSpec() throws IOException {
    boolean found =
        cases(load())
            .anyMatch(c -> c.get("name").asText().equals("status explanation spec worked example"));

    assertTrue(found, "golden/explanation.json should contain the spec's worked example");
  }

  @Test
  void reasonCountsMatchTheCases() throws IOException {
    JsonNode vectors = load();
    Map<ExplanationReason, Integer> counted = new EnumMap<>(ExplanationReason.class);
    cases(vectors)
        .flatMap(testCase -> explain(testCase).stream())
        .forEach(explanation -> counted.merge(explanation.reason(), 1, Integer::sum));

    JsonNode reasonCounts = vectors.get("reason_counts");
    assertEquals(ExplanationReason.values().length, reasonCounts.size(), "number of reason counts");
    Map<ExplanationReason, Integer> published = new EnumMap<>(ExplanationReason.class);
    for (ExplanationReason reason : ExplanationReason.values()) {
      published.put(reason, reasonCounts.get(reason.name()).asInt());
    }
    assertEquals(published, counted);
  }

  private static JsonNode load() throws IOException {
    return GoldenVectors.load("explanation.json", 1);
  }

  private static Stream<JsonNode> cases(JsonNode vectors) {
    return StreamSupport.stream(vectors.get("cases").spliterator(), false);
  }

  private static List<StatusExplanation> explain(JsonNode testCase) {
    BaselineAnalyzer analyzer = GoldenVectors.baselineAnalyzer(testCase.get("params"));
    List<BaselineAssessment> assessments =
        analyzer.assess(GoldenVectors.nights(testCase.get("nights")));
    return StatusExplainer.withDefaults().explain(assessments);
  }

  private static void check(JsonNode testCase) {
    List<StatusExplanation> actual = explain(testCase);

    JsonNode expected = testCase.get("expected");
    assertEquals(expected.size(), actual.size(), "number of explanations");
    for (int i = 0; i < expected.size(); i++) {
      checkNight(expected.get(i), actual.get(i));
    }
  }

  private static void checkNight(JsonNode expected, StatusExplanation actual) {
    String night = "night " + expected.get("date").asText() + ": ";
    Set<String> fields = new HashSet<>();
    expected.fieldNames().forEachRemaining(fields::add);
    assertEquals(NIGHT_FIELDS, fields, night + "field names");

    assertEquals(LocalDate.parse(expected.get("date").asText()), actual.date(), night + "date");
    // Already covered by GoldenBaselineTest; here it confirms the input matches the reference.
    assertEquals(
        BaselineStatus.valueOf(expected.get("status").asText()), actual.status(), night + "status");
    assertEquals(
        ExplanationReason.valueOf(expected.get("reason").asText()),
        actual.reason(),
        night + "reason");
    assertEquals(
        optional(expected.get("compared_with_date"), LocalDate::parse),
        actual.comparedWithDate(),
        night + "compared with date");
    assertEquals(
        optional(expected.get("previous_status"), BaselineStatus::valueOf),
        actual.previousStatus(),
        night + "previous status");
    assertEquals(
        optional(expected.get("status_on_previous_baseline"), BaselineStatus::valueOf),
        actual.statusOnPreviousBaseline(),
        night + "status on previous baseline");
  }

  private static <T> Optional<T> optional(JsonNode value, Function<String, T> parse) {
    return value.isNull() ? Optional.empty() : Optional.of(parse.apply(value.asText()));
  }
}
