"""Shared-channel contention v0: carriers on the same channel split its capacity in proportion to their demand."""

import numpy as np
from numpy.typing import ArrayLike, NDArray

from e2eps_perf.units import FloatArray, _as_float_array


def _membership(channel_ids: NDArray[np.int64], channel_count: int) -> FloatArray:
    """One-hot matrix of shape (carriers, channels)."""
    return (channel_ids[:, None] == np.arange(channel_count)[None, :]).astype(np.float64)


def contention_scale(*, demand_bps: ArrayLike, channel_capacity_bps: ArrayLike, channel_ids: ArrayLike) -> FloatArray:
    """Return, per channel, the factor min(1, capacity / total demand) applied to every carrier on that channel.

    ``demand_bps`` has shape (..., carriers), ``channel_ids`` has shape (carriers,) with values in
    ``range(channels)`` and ``channel_capacity_bps`` has shape (..., channels).
    """
    ids = np.asarray(channel_ids, dtype=np.int64)
    capacity = _as_float_array(channel_capacity_bps)
    total_demand = _as_float_array(demand_bps) @ _membership(ids, capacity.shape[-1])
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = capacity / total_demand
    return np.where(total_demand > capacity, ratio, 1.0)


def shared_channel_bps(*, demand_bps: ArrayLike, channel_capacity_bps: ArrayLike, channel_ids: ArrayLike) -> FloatArray:
    """Return the capacity each carrier obtains on its shared channel, never above its demand."""
    demand = _as_float_array(demand_bps)
    ids = np.asarray(channel_ids, dtype=np.int64)
    scale = contention_scale(demand_bps=demand, channel_capacity_bps=channel_capacity_bps, channel_ids=ids)
    return demand * (scale @ _membership(ids, scale.shape[-1]).T)
