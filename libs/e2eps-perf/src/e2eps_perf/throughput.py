"""Symbol rate, capacity, served throughput and path bottleneck."""

import numpy as np
from numpy.typing import ArrayLike

from e2eps_perf.units import FloatArray, _as_float_array


def symbol_rate_baud(*, bandwidth_hz: ArrayLike, rolloff: float) -> FloatArray:
    """Return the symbol rate that fits a bandwidth for a given roll-off factor."""
    return _as_float_array(bandwidth_hz) / (1.0 + rolloff)


def capacity_bps(*, bandwidth_hz: ArrayLike, rolloff: float, bits_per_symbol: ArrayLike) -> FloatArray:
    """Return the information rate of a carrier: symbol rate times net bits per symbol."""
    return symbol_rate_baud(bandwidth_hz=bandwidth_hz, rolloff=rolloff) * _as_float_array(bits_per_symbol)


def served_bps(*, capacity_bps: ArrayLike, demand_bps: ArrayLike) -> FloatArray:
    """Return the throughput actually carried: the smaller of capacity and demand."""
    return np.minimum(_as_float_array(capacity_bps), _as_float_array(demand_bps))


def path_bottleneck_bps(segment_capacity_bps: ArrayLike, *, valid: ArrayLike, axis: int = -1) -> FloatArray:
    """Return the end-to-end capacity of a regenerative path: the minimum over its valid segments."""
    capacity = np.where(np.asarray(valid, dtype=np.bool_), _as_float_array(segment_capacity_bps), np.inf)
    return capacity.min(axis=axis)
