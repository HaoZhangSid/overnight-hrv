import math

import numpy as np
import pytest

from overnight_hrv import validate_rr_intervals


def test_keeps_the_given_durations() -> None:
    np.testing.assert_array_equal(validate_rr_intervals([812.5, 790.0]), [812.5, 790.0])


@pytest.mark.parametrize("millis", [150.0, 3000.0])
def test_accepts_implausible_but_positive_durations(millis: float) -> None:
    np.testing.assert_array_equal(validate_rr_intervals([millis]), [millis])


@pytest.mark.parametrize("millis", [0.0, -1.0, math.nan, math.inf, -math.inf])
def test_rejects_durations_that_are_not_finite_and_positive(millis: float) -> None:
    with pytest.raises(ValueError, match="finite, positive"):
        validate_rr_intervals([800.0, millis])
