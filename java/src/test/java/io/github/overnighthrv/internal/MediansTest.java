package io.github.overnighthrv.internal;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import org.junit.jupiter.api.Test;

class MediansTest {

  @Test
  void oddCountReturnsTheMiddleValue() {
    assertEquals(805.0, Medians.medianInPlace(new double[] {820, 790, 805}, 3));
  }

  @Test
  void evenCountReturnsTheMeanOfTheTwoMiddleValues() {
    assertEquals(807.5, Medians.medianInPlace(new double[] {810, 1600, 790, 805}, 4));
  }

  @Test
  void usesOnlyTheFirstCountValues() {
    assertEquals(800.0, Medians.medianInPlace(new double[] {800, 9999, 9999}, 1));
  }

  @Test
  void rejectsCountOutsideTheBuffer() {
    assertThrows(IllegalArgumentException.class, () -> Medians.medianInPlace(new double[2], 0));
    assertThrows(IllegalArgumentException.class, () -> Medians.medianInPlace(new double[2], 3));
  }
}
