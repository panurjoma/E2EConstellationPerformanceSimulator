"""Shared-capacity contention: each member (terminal or carrier) has a plan share, unused share is reused."""

from typing import NamedTuple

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


class AirtimeShare(NamedTuple):
    """Result of airtime contention, shape (..., members).

    ``fraction`` is the airtime each member uses, ``throughput_bps`` what it gets and ``available_rate_bps`` the rate
    it could reach with the airtime the other members leave free (the service rate of its queue).
    """

    fraction: FloatArray
    throughput_bps: FloatArray
    available_rate_bps: FloatArray


def share_airtime(*, capacity_bps: ArrayLike, share: ArrayLike, demand_bps: ArrayLike) -> AirtimeShare:
    """Split the time (or bandwidth) of a carrier among members that each see their own capacity.

    ``capacity_bps`` is the rate a member would get with the whole carrier (its own MODCOD), shape (..., members).
    Each member needs ``demand / capacity`` of the airtime; airtime is shared by plan share, capped at that need,
    with unused airtime reused (``share_capacity_bps`` on a unit resource). A member with no capacity uses no airtime.
    """
    capacity, demand = np.broadcast_arrays(_as_float_array(capacity_bps), _as_float_array(demand_bps))
    airtime_need = np.divide(demand, capacity, out=np.zeros(demand.shape), where=capacity > 0.0)
    fraction = share_capacity_bps(capacity_bps=1.0, share=share, demand_bps=airtime_need)
    free = np.clip(1.0 - fraction.sum(axis=-1, keepdims=True) + fraction, 0.0, 1.0)
    return AirtimeShare(fraction=fraction, throughput_bps=fraction * capacity, available_rate_bps=free * capacity)
