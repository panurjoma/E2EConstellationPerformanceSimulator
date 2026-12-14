"""Availability of paths and carriers, and its aggregation over time or population."""

import numpy as np
from numpy.typing import ArrayLike

from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray, _as_float_array


def path_available(hop_up: ArrayLike, *, axis: int = -1) -> BoolArray:
    """A path is available when every hop on it is up."""
    return np.asarray(hop_up, dtype=np.bool_).all(axis=axis)


def carrier_available(path_up: ArrayLike, *, axis: int = -1) -> BoolArray:
    """A carrier ID is available when at least one of its overlapping beam paths is up (ADR-E2EPS-015)."""
    return np.asarray(path_up, dtype=np.bool_).any(axis=axis)


def availability_fraction(available: ArrayLike, *, axis: int = 0, weights: ArrayLike | None = None) -> FloatArray:
    """Return the (optionally weighted) fraction of available samples along an axis, for example time steps."""
    flags = np.asarray(available, dtype=np.float64)
    if weights is None:
        return flags.mean(axis=axis)
    return np.average(flags, axis=axis, weights=_as_float_array(weights))
