package io.github.overnighthrv.internal;

import java.util.Arrays;

/** Median calculation shared by the algorithms. Not part of the public API. */
public final class Medians {

  private Medians() {}

  /**
   * Returns the median of the first {@code count} values, which are sorted in place.
   *
   * <p>For an even count the median is the mean of the two middle values, matching NumPy's {@code
   * median} so that the Java and Python implementations agree bit for bit.
   *
   * @param values the buffer holding the values; its first {@code count} elements are reordered
   * @param count the number of values to use; at least one
   * @return the median
   * @throws IllegalArgumentException if {@code count} is not between 1 and {@code values.length}
   */
  public static double medianInPlace(double[] values, int count) {
    if (count < 1 || count > values.length) {
      throw new IllegalArgumentException(
          "count must be between 1 and " + values.length + ", but was " + count);
    }
    Arrays.sort(values, 0, count);
    int middle = count / 2;
    if (count % 2 == 1) {
      return values[middle];
    }
    return (values[middle - 1] + values[middle]) / 2.0;
  }
}
