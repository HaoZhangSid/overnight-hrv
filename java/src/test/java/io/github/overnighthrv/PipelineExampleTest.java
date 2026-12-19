package io.github.overnighthrv;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.IntStream;
import org.junit.jupiter.api.Test;

/** Runs the whole pipeline the way the README example shows it. Keep the two in step. */
class PipelineExampleTest {

  /** 800, 850, 800, ...: RMSSD of exactly 50 ms, plus one missed beat. */
  private static List<RrInterval> recordNight(double shortMillis, double longMillis) {
    List<RrInterval> intervals =
        new ArrayList<>(
            IntStream.range(0, 20_000)
                .mapToObj(i -> RrInterval.ofMillis(i % 2 == 0 ? shortMillis : longMillis))
                .toList());
    intervals.set(1000, RrInterval.ofMillis(shortMillis + longMillis));
    intervals.remove(1001);
    return intervals;
  }

  @Test
  void aWeekOfOrdinaryNightsThenAPoorOne() {
    List<NightlyRmssd> history = new ArrayList<>();
    LocalDate firstNight = LocalDate.of(2026, 3, 1);
    double[] spreads = {50, 46, 54, 48, 52, 47, 53, 30}; // the last night is clearly lower
    for (int day = 0; day < spreads.length; day++) {
      List<RrInterval> rrIntervals = recordNight(800, 800 + spreads[day]);
      LocalDate today = firstNight.plusDays(day);

      // README example starts here
      ArtifactDetection detection = ArtifactDetector.withDefaults().detect(rrIntervals);
      RmssdResult rmssd = RmssdCalculator.withDefaults().calculate(detection);
      history.add(NightlyRmssd.of(today, rmssd));

      List<BaselineAssessment> assessments = BaselineAnalyzer.withDefaults().assess(history);
      BaselineAssessment tonight = assessments.get(assessments.size() - 1);
      // README example ends here

      if (day < 7) {
        assertEquals(BaselineStatus.BASELINE_LEARNING, tonight.status());
      } else {
        assertEquals(BaselineStatus.BELOW_NORMAL, tonight.status());
        assertEquals(30.0, tonight.rmssdMillis().orElseThrow(), 1e-9);
        assertEquals(-0.40, tonight.relativeDeviation().orElseThrow(), 0.01);
      }
    }
  }
}
