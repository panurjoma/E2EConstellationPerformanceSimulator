"""Combine overlapping beam paths of one carrier ID and serve its terminals."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import ArrayLike

from e2eps.evaluator.models import CarrierPerformance, PathPerformance
from e2eps_perf.availability import carrier_available
from e2eps_perf.contention import share_capacity_bps, validate_shares
from e2eps_perf.units import FloatArray

NO_PATH_SERVING = -1


def evaluate_carrier(paths: Sequence[PathPerformance]) -> CarrierPerformance:
    """Serve a carrier ID from its beam paths: the first available path in priority order carries it.

    The carrier is available if any path is (ADR-E2EPS-015). When none is, the reason of the first path is reported.
    """
    if not paths:
        raise ValueError("a carrier needs at least one path")
    available = np.stack([path.available for path in paths], axis=-1)
    serving = np.argmax(available, axis=-1)
    carrier_up = carrier_available(available)

    def _pick(values: list[FloatArray]) -> FloatArray:
        return np.take_along_axis(np.stack(values, axis=-1), serving[..., None], axis=-1)[..., 0]

    return CarrierPerformance(
        serving_path=np.where(carrier_up, serving, NO_PATH_SERVING).astype(np.int64),
        capacity_bps=np.where(carrier_up, _pick([path.capacity_bps for path in paths]), 0.0),
        delay_s=np.where(carrier_up, _pick([path.delay_s for path in paths]), np.inf),
        available=carrier_up,
        reason=np.where(carrier_up, 0, paths[0].reason).astype(np.int64),
    )


def serve_terminals(carrier: CarrierPerformance, *, share: ArrayLike, demand_bps: ArrayLike) -> FloatArray:
    """Return the throughput of each terminal, shape (steps, terminals), from the plan percentage shares."""
    validate_shares(share)
    return share_capacity_bps(capacity_bps=carrier.capacity_bps, share=share, demand_bps=demand_bps)
