package io.github.overnighthrv;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

class RrIntervalTest {

  @Test
  void keepsTheGivenDuration() {
    assertEquals(812.5, RrInterval.ofMillis(812.5).millis());
  }

  @ParameterizedTest
  @ValueSource(doubles = {150.0, 3000.0})
  void acceptsImplausibleButPositiveDurationsSoArtifactCorrectionCanSeeThem(double millis) {
    assertEquals(millis, RrInterval.ofMillis(millis).millis());
  }

  @ParameterizedTest
  @ValueSource(
      doubles = {0.0, -1.0, Double.NaN, Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY})
  void rejectsDurationsThatAreNotFiniteAndPositive(double millis) {
    IllegalArgumentException error =
        assertThrows(IllegalArgumentException.class, () -> RrInterval.ofMillis(millis));

    assertTrue(
        error.getMessage().contains(String.valueOf(millis)),
        "The error message should name the rejected value");
  }

  @Test
  void intervalsWithTheSameDurationAreEqual() {
    assertEquals(RrInterval.ofMillis(800), RrInterval.ofMillis(800));
  }
}
