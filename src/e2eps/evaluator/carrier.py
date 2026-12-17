"""Serve each terminal of a carrier from its single path and share the carrier's airtime among them (ADR-E2EPS-023)."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import ArrayLike

from e2eps.evaluator.models import PathPerformance, TerminalPerformance
from e2eps_perf.contention import share_airtime, validate_shares
from e2eps_perf.delay import queueing_delay_s
from e2eps_perf.diagnostics import ReasonCode

NO_MODCOD = -1


def _stack_terminals(values: list[np.ndarray]) -> np.ndarray:
    return np.stack(values, axis=-1)


def evaluate_terminals(
    paths: Sequence[PathPerformance], *, share: ArrayLike, demand_bps: ArrayLike, packet_bits: float
) -> TerminalPerformance:
    """Share the carrier's airtime among its terminals, each at its own path's capacity.

    ``paths`` holds one ``evaluate_path`` result per terminal, in the order of ``share`` and ``demand_bps``
    (shape (terminals,) or (steps, terminals)). A terminal's queue is served at the rate the others leave free, so its
    delay is the path's propagation and processing plus M/M/1 queueing of its demand at that rate. Lost packets
    still use airtime, so goodput is the throughput times ``1 - loss_rate`` (ADR-E2EPS-024). Where a path is
    unavailable the terminal takes no capacity, infinite delay, loss 1, NaN SINR and margin and MODCOD index -1.
    """
    if not paths:
        raise ValueError("a carrier needs at least one terminal")
    validate_shares(share)
    available = _stack_terminals([path.available for path in paths])

    def _served(values: list[np.ndarray], fill: float) -> np.ndarray:
        return np.where(available, _stack_terminals(values), fill)

    capacity = _served([path.capacity_bps for path in paths], 0.0)
    demand = np.broadcast_to(np.asarray(demand_bps, dtype=np.float64), capacity.shape)
    airtime = share_airtime(capacity_bps=capacity, share=share, demand_bps=demand)
    queueing = queueing_delay_s(capacity_bps=airtime.available_rate_bps, load_bps=demand, packet_bits=packet_bits)
    loss = _served([path.loss_rate for path in paths], 1.0)
    return TerminalPerformance(
        capacity_bps=capacity,
        airtime_fraction=airtime.fraction,
        throughput_bps=airtime.throughput_bps,
        loss_rate=loss,
        goodput_bps=airtime.throughput_bps * (1.0 - loss),
        delay_s=np.where(available, _stack_terminals([path.base_delay_s for path in paths]) + queueing, np.inf),
        available=available,
        reason=np.where(available, ReasonCode.OK, _stack_terminals([path.reason for path in paths])).astype(np.int64),
        sinr_db=_served([path.sinr_db for path in paths], np.nan),
        margin_db=_served([path.margin_db for path in paths], np.nan),
        modcod_index=_served([path.modcod_index for path in paths], NO_MODCOD).astype(np.int64),
    )
