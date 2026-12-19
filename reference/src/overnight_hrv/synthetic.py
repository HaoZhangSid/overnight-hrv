"""Synthetic RR interval recordings with known ground truth, for testing.

Real recordings never tell you which beats are artifacts. Synthetic ones do: the generator starts
from clean, physiologically shaped data and then injects artifacts at positions it records.
"""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SyntheticRecording:
    """An RR interval series together with the indices of the injected artifacts."""

    rr_millis: np.ndarray
    artifact_indices: frozenset[int]


def clean_night(
    beat_count: int,
    *,
    mean_millis: float = 900.0,
    respiratory_amplitude_millis: float = 40.0,
    breaths_per_beat: float = 0.25,
    noise_sd_millis: float = 15.0,
    seed: int = 0,
) -> np.ndarray:
    """Generate artifact-free RR intervals.

    The heart speeds up when breathing in and slows down when breathing out (respiratory sinus
    arrhythmia). The generator models that as a sine wave on top of the mean interval, plus
    Gaussian noise. With the defaults, every interval stays within about 10 % of its neighbours'
    median, well inside the 20 % detection threshold.
    """
    rng = np.random.default_rng(seed)
    beats = np.arange(beat_count)
    respiration = respiratory_amplitude_millis * np.sin(2 * np.pi * breaths_per_beat * beats)
    noise = rng.normal(0.0, noise_sd_millis, beat_count)
    return mean_millis + respiration + noise


def nightly_rmssd_series(
    night_count: int,
    *,
    typical_millis: float = 45.0,
    log_sd: float = 0.08,
    seed: int = 0,
) -> np.ndarray:
    """Generate one overnight RMSSD per night with a stable personal baseline.

    Night-to-night variation is log-normal: ln(RMSSD) is drawn from a normal distribution around
    ln(typical_millis), so the true baseline centre is known.
    """
    rng = np.random.default_rng(seed)
    return np.exp(rng.normal(np.log(typical_millis), log_sd, night_count))


def with_missed_beat(rr_millis: np.ndarray, index: int) -> SyntheticRecording:
    """Merge intervals ``index`` and ``index + 1``, as if the beat between them went undetected."""
    merged = rr_millis[index] + rr_millis[index + 1]
    rr = np.concatenate([rr_millis[:index], [merged], rr_millis[index + 2 :]])
    return SyntheticRecording(rr, frozenset({index}))


def with_extra_beat(rr_millis: np.ndarray, index: int, split: float = 0.4) -> SyntheticRecording:
    """Split interval ``index`` in two, as if noise was detected as an extra beat."""
    first = rr_millis[index] * split
    second = rr_millis[index] - first
    rr = np.concatenate([rr_millis[:index], [first, second], rr_millis[index + 1 :]])
    return SyntheticRecording(rr, frozenset({index, index + 1}))


def with_spike(rr_millis: np.ndarray, index: int, value_millis: float) -> SyntheticRecording:
    """Replace interval ``index`` with an arbitrary value, such as a motion artifact."""
    rr = rr_millis.copy()
    rr[index] = value_millis
    return SyntheticRecording(rr, frozenset({index}))
