package io.github.overnighthrv;

/**
 * A person's normal RMSSD range, derived from their recent nights.
 *
 * @param typicalMillis the centre of the range: the geometric mean of the baseline nights
 * @param lowerMillis the lower end of the range, inclusive
 * @param upperMillis the upper end of the range, inclusive
 * @since 0.1.0
 */
public record NormalRange(double typicalMillis, double lowerMillis, double upperMillis) {}
