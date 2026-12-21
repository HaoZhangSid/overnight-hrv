"""From beat annotations to RR intervals and the reference labels used to judge artifact detection.

Annotation symbols follow the MIT-BIH / WFDB conventions; beat classes follow the grouping of
ANSI/AAMI EC57:2012, used in most arrhythmia studies.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

BEAT_SYMBOLS = frozenset("NLRBAaJSVrFejnE/fQ?")
"""Annotation symbols that mark a heartbeat. Everything else (rhythm changes, noise, ...) is not."""

AAMI_CLASSES: dict[str, frozenset[str]] = {
    "N": frozenset("NLRej"),  # normal, bundle branch block, escape beats
    "S": frozenset("AaJSn"),  # supraventricular ectopic beats
    "V": frozenset("VEr"),  # ventricular ectopic beats
    "F": frozenset("F"),  # fusion of ventricular and normal beat
    "Q": frozenset("/fQ?B"),  # paced, fusion of paced and normal, unclassifiable
}
"""Every beat symbol, grouped by AAMI class. ``B`` (bundle branch block, unspecified) does not
occur in the MIT-BIH ``.atr`` files; it is placed in Q here."""

GAP_SYMBOLS = frozenset("!|x[]")
"""Non-beat annotations that mean an interval is not a sinus NN interval even if both of its beats
are N class: ventricular flutter wave (``!``) and flutter start and end (``[`` ``]``), isolated
QRS-like artifact (``|``) and non-conducted P wave (``x``)."""

NOISE_SYMBOL = "~"
"""Change in signal quality. Used only in a sensitivity analysis, not in the strict reference."""

N_CLASS_SYMBOLS = AAMI_CLASSES["N"]


@dataclass(frozen=True)
class Beats:
    """The heartbeats of one record: sample index of each beat and its annotation symbol."""

    samples: NDArray[np.int64]
    symbols: tuple[str, ...]


def select_beats(samples: Sequence[int], symbols: Sequence[str]) -> Beats:
    """Keep only the annotations that mark a heartbeat, in their original order."""
    if len(samples) != len(symbols):
        raise ValueError(f"Got {len(samples)} samples but {len(symbols)} symbols")
    keep = [i for i, symbol in enumerate(symbols) if symbol in BEAT_SYMBOLS]
    return Beats(
        samples=np.asarray([samples[i] for i in keep], dtype=np.int64),
        symbols=tuple(symbols[i] for i in keep),
    )


def aami_class(symbol: str) -> str:
    """The AAMI class (N, S, V, F or Q) of one beat symbol."""
    for name, members in AAMI_CLASSES.items():
        if symbol in members:
            return name
    raise ValueError(f"Not a beat symbol: {symbol!r}")


def rr_intervals_millis(beat_samples: NDArray[np.int64], sampling_hz: float) -> NDArray[np.float64]:
    """Time between consecutive beats in milliseconds: one interval fewer than there are beats."""
    return np.diff(beat_samples).astype(np.float64) * 1000.0 / sampling_hz


def clean_nn_mask(beat_symbols: Sequence[str]) -> NDArray[np.bool_]:
    """For each RR interval, whether it is a clean normal-to-normal (NN) interval.

    Interval ``i`` lies between beats ``i`` and ``i + 1``. It is clean when both beats are in the
    AAMI N class: the standard definition of the intervals that HRV may be computed from.
    """
    normal_beat = np.array([symbol in N_CLASS_SYMBOLS for symbol in beat_symbols], dtype=bool)
    return normal_beat[:-1] & normal_beat[1:]


def ectopic_classes_per_interval(beat_symbols: Sequence[str]) -> list[frozenset[str]]:
    """For each RR interval, the AAMI classes other than N of its two bounding beats.

    Empty for a clean NN interval. Used to see which kinds of beats the detector catches.
    """
    classes = [aami_class(symbol) for symbol in beat_symbols]
    return [frozenset({classes[i], classes[i + 1]} - {"N"}) for i in range(len(beat_symbols) - 1)]


def spans_annotation(
    beat_samples: NDArray[np.int64], annotation_samples: Sequence[int]
) -> NDArray[np.bool_]:
    """For each RR interval, whether an annotation lies strictly between its two beats."""
    spans = np.zeros(max(len(beat_samples) - 1, 0), dtype=bool)
    after = np.searchsorted(beat_samples, np.asarray(annotation_samples, dtype=np.int64))
    for sample, j in zip(annotation_samples, after, strict=True):
        if 0 < j < len(beat_samples) and sample < beat_samples[j]:
            spans[j - 1] = True
    return spans


def hrv_clean_mask(
    clean_nn: NDArray[np.bool_],
    rr_millis: NDArray[np.float64],
    spans_gap: NDArray[np.bool_],
    max_millis: float = 2000.0,
) -> NDArray[np.bool_]:
    """The strict reference: clean NN intervals that span no gap annotation and are not too long.

    Removes intervals that the N-class rule calls clean but no HRV analyst would use, such as an
    interval across a ventricular flutter episode or a pause after a non-conducted P wave.
    """
    return clean_nn & ~spans_gap & (rr_millis <= max_millis)
