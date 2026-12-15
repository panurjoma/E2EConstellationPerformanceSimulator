"""Delay components: propagation, queueing and path total."""

import numpy as np
from numpy.typing import ArrayLike

from e2eps_perf.units import FloatArray, _as_float_array

SPEED_OF_LIGHT_M_S = 299_792_458.0


def propagation_delay_s(distance_m: ArrayLike) -> FloatArray:
    """Return the free-space propagation delay of each hop."""
    return _as_float_array(distance_m) / SPEED_OF_LIGHT_M_S


def queueing_delay_s(*, capacity_bps: ArrayLike, load_bps: ArrayLike, packet_bits: float) -> FloatArray:
    """Return the M/M/1 sojourn time (waiting plus service) 1/(mu - lambda) of a link.

    The delay is ``inf`` when the load reaches or exceeds the capacity.
    """
    service_rate = _as_float_array(capacity_bps) / packet_bits
    arrival_rate = _as_float_array(load_bps) / packet_bits
    spare = service_rate - arrival_rate
    with np.errstate(divide="ignore"):
        return np.where(spare > 0.0, 1.0 / np.where(spare > 0.0, spare, 1.0), np.inf)


def path_delay_s(propagation_s: ArrayLike, *, processing_s: ArrayLike, queueing_s: ArrayLike, axis: int = -1) -> FloatArray:
    """Return the end-to-end one-way delay: the sum over the hop axis of propagation, processing and queueing."""
    total = _as_float_array(propagation_s) + _as_float_array(processing_s) + _as_float_array(queueing_s)
    return total.sum(axis=axis)
