"""Shared capacity of transport links crossed by several flows (pure numpy, ADR-E2EPS-039).

``uses`` has shape (steps, flows, links) and says which links each flow crosses at each step. A link carrying more
than its capacity cuts every flow on it by the same factor; a flow crossing several links takes its smallest factor.
One pass: capacity freed on a link by a cut elsewhere is not handed to the other flows.
"""

import numpy as np
from numpy.typing import ArrayLike

from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray


def _as_uses(uses: ArrayLike) -> BoolArray:
    crossing = np.asarray(uses, dtype=np.bool_)
    if crossing.ndim != 3:
        raise ValueError("uses must have shape (steps, flows, links)")
    return crossing


def link_load_bps(flow_bps: ArrayLike, *, uses: ArrayLike) -> FloatArray:
    """Rate each link carries at each step, shape (steps, links), from the flow rates (steps, flows)."""
    crossing = _as_uses(uses)
    rate = np.broadcast_to(np.asarray(flow_bps, dtype=np.float64), crossing.shape[:2])
    return np.asarray(np.einsum("sf,sfl->sl", rate, crossing.astype(np.float64)), dtype=np.float64)


def link_scale(load_bps: ArrayLike, *, capacity_bps: ArrayLike) -> FloatArray:
    """Factor each link applies to its flows: ``min(1, capacity / load)``; 1 when the link carries nothing."""
    load = np.asarray(load_bps, dtype=np.float64)
    capacity = np.broadcast_to(np.asarray(capacity_bps, dtype=np.float64), load.shape)
    if np.any(capacity < 0.0):
        raise ValueError("capacity_bps must be non-negative")
    ratio = np.divide(capacity, load, out=np.ones_like(load), where=load > 0.0)
    return np.minimum(ratio, 1.0)


def flow_scale(scale: ArrayLike, *, uses: ArrayLike) -> FloatArray:
    """Smallest factor over the links each flow crosses, shape (steps, flows); 1 for a flow crossing none."""
    crossing = _as_uses(uses)
    factors = np.asarray(scale, dtype=np.float64)[:, None, :]
    return np.asarray(np.where(crossing, factors, 1.0).min(axis=-1, initial=1.0), dtype=np.float64)


def share_link_capacity(flow_bps: ArrayLike, *, uses: ArrayLike, capacity_bps: ArrayLike) -> FloatArray:
    """Factor to apply to each flow so that no link carries more than its capacity, shape (steps, flows)."""
    load = link_load_bps(flow_bps, uses=uses)
    return flow_scale(link_scale(load, capacity_bps=capacity_bps), uses=uses)
