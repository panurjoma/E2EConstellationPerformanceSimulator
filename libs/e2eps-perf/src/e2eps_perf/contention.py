"""Shared-capacity contention: each member (terminal or carrier) has a plan share, unused share is reused."""

import numpy as np
from numpy.typing import ArrayLike

from e2eps_perf.units import FloatArray, _as_float_array


def validate_shares(share: ArrayLike, *, axis: int = -1) -> None:
    """Raise if a share is negative or the shares of a resource add up to more than 100%."""
    fractions = _as_float_array(share)
    if np.any(fractions < 0.0):
        raise ValueError("shares must not be negative")
    if np.any(fractions.sum(axis=axis) > 1.0 + 1e-9):
        raise ValueError("shares of a resource must add up to at most 1.0")


def share_capacity_bps(*, capacity_bps: ArrayLike, share: ArrayLike, demand_bps: ArrayLike) -> FloatArray:
    """Split a capacity among members by plan share, capped at demand, redistributing unused capacity.

    The last axis is the member axis. ``capacity_bps`` has the leading shape (one value per resource and step),
    ``share`` and ``demand_bps`` have shape (..., members). Each round gives the remaining capacity to the members
    that still want more, proportionally to their share; every round saturates at least one member or exhausts
    the capacity, so ``members`` rounds are enough.
    """
    demand = _as_float_array(demand_bps)
    weights = np.broadcast_to(_as_float_array(share), demand.shape)
    remaining = np.broadcast_to(_as_float_array(capacity_bps), demand.shape[:-1]).copy()
    allocation = np.zeros_like(demand)
    for _ in range(demand.shape[-1]):
        wanting = (demand - allocation) > 0.0
        active_weight = np.where(wanting, weights, 0.0)
        total_weight = active_weight.sum(axis=-1)
        with np.errstate(divide="ignore", invalid="ignore"):
            offer = np.where(total_weight[..., None] > 0.0, remaining[..., None] * active_weight / total_weight[..., None], 0.0)
        taken = np.minimum(offer, demand - allocation)
        allocation += taken
        remaining = remaining - taken.sum(axis=-1)
    return allocation
