"""RR intervals: the time between two consecutive heartbeats, in milliseconds."""

import numpy as np
from numpy.typing import ArrayLike, NDArray


def validate_rr_intervals(rr_millis: ArrayLike) -> NDArray[np.float64]:
    """Return the RR intervals as a float array, rejecting values that are not measurements.

    Mirrors ``io.github.overnighthrv.RrInterval`` in the Java library: every value must be
    finite and greater than zero. Physiologically implausible values (for example 3000 ms) are
    kept on purpose, because artifact correction needs to see them.

    Raises:
        ValueError: if any value is not finite or not greater than zero.
    """
    rr = np.asarray(rr_millis, dtype=np.float64)
    invalid = ~np.isfinite(rr) | (rr <= 0)
    if invalid.any():
        first_bad = rr[invalid][0]
        raise ValueError(
            f"RR interval must be a finite, positive number of milliseconds, but was {first_bad}"
        )
    return rr
