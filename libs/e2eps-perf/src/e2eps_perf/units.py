"""dB and linear conversions that tolerate zero and infinite values."""

import numpy as np
from numpy.typing import ArrayLike, NDArray

FloatArray = NDArray[np.float64]


def _as_float_array(values: ArrayLike) -> FloatArray:
    return np.asarray(values, dtype=np.float64)


def db_to_linear(values_db: ArrayLike) -> FloatArray:
    """Convert dB to a linear power ratio. ``-inf`` dB gives 0 and ``+inf`` dB gives ``inf``."""
    return np.power(10.0, _as_float_array(values_db) / 10.0)


def linear_to_db(values: ArrayLike) -> FloatArray:
    """Convert a linear power ratio to dB. 0 gives ``-inf`` and ``inf`` gives ``inf``; negative values give NaN."""
    array = _as_float_array(values)
    with np.errstate(divide="ignore", invalid="ignore"):
        return 10.0 * np.log10(array)
