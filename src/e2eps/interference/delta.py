"""Plan interference deltas as extra interference power, and the combination per interference mode (ADR-E2EPS-028).

A delta of ``D`` dB on its own lowers a hop's SINR by ``D`` dB when it adds ``I = N * (10^(D/10) - 1)``. The deltas
of a hop's transmit and receive sides add their interference powers. NaN marks an absent side.
"""

import numpy as np
from numpy.typing import ArrayLike

from e2eps_perf.units import FloatArray, _as_float_array, db_to_linear


def delta_degradation(delta_db: ArrayLike) -> FloatArray:
    """Interference-to-noise ratio ``10^(D/10) - 1`` of a delta in dB; 0 where the delta is NaN (absent)."""
    delta = _as_float_array(delta_db)
    return np.where(np.isnan(delta), 0.0, db_to_linear(np.nan_to_num(delta)) - 1.0)


def plan_delta_interference_w(*, noise_w: ArrayLike, tx_delta_db: ArrayLike, rx_delta_db: ArrayLike) -> FloatArray:
    """Interference of the transmit-side and receive-side deltas of each hop, in the units of ``noise_w``."""
    return _as_float_array(noise_w) * (delta_degradation(tx_delta_db) + delta_degradation(rx_delta_db))


def combine_interference(*, computed_w: ArrayLike, delta_w: ArrayLike, use_computed: bool, use_delta: bool) -> FloatArray:
    """Interference added to a hop: computed, plan delta, or both."""
    computed, delta = _as_float_array(computed_w), _as_float_array(delta_w)
    zero = np.zeros(np.broadcast_shapes(computed.shape, delta.shape))
    return zero + (computed if use_computed else 0.0) + (delta if use_delta else 0.0)
