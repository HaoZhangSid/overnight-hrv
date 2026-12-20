package io.github.overnighthrv;

import static org.junit.jupiter.api.Assertions.assertEquals;

import com.fasterxml.jackson.databind.JsonNode;
import java.io.IOException;
import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import java.util.function.Function;
import java.util.stream.Stream;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.TestFactory;

/**
 * Runs every case in {@code golden/explanation.json}. Statuses, reasons and dates are exact
 * strings, so every field must match the Python reference exactly.
 */
class GoldenExplanationTest {

  @TestFactory
  Stream<DynamicTest> matchesThePythonReference() throws IOException {
    JsonNode vectors = GoldenVectors.load("explanation.json", 1);
    return GoldenVectors.dynamicTests(vectors, GoldenExplanationTest::check);
  }

  private static void check(JsonNode testCase) {
    BaselineAnalyzer analyzer = GoldenVectors.baselineAnalyzer(testCase.get("params"));
    List<BaselineAssessment> assessments =
        analyzer.assess(GoldenVectors.nights(testCase.get("nights")));

    List<StatusExplanation> actual = StatusExplainer.explain(assessments);

    JsonNode expected = testCase.get("expected");
    assertEquals(expected.size(), actual.size(), "number of explanations");
    for (int i = 0; i < expected.size(); i++) {
      checkNight(expected.get(i), assessments.get(i), actual.get(i));
    }
  }

  private static void checkNight(
      JsonNode expected, BaselineAssessment assessment, StatusExplanation actual) {
    String night = "night " + expected.get("date").asText() + ": ";
    assertEquals(LocalDate.parse(expected.get("date").asText()), actual.date(), night + "date");
    assertEquals(
        BaselineStatus.valueOf(expected.get("status").asText()),
        assessment.status(),
        night + "status");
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
