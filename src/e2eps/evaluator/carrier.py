"""Serve each terminal of a carrier from its paths and share the carrier's airtime among them (ADR-E2EPS-023)."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import ArrayLike

from e2eps.evaluator.models import CarrierPerformance, PathPerformance, TerminalPerformance
from e2eps_perf.availability import carrier_available
from e2eps_perf.contention import share_airtime, validate_shares
from e2eps_perf.delay import queueing_delay_s
from e2eps_perf.diagnostics import ReasonCode

NO_PATH_SERVING = -1
NO_MODCOD = -1


def evaluate_carrier(paths: Sequence[PathPerformance]) -> CarrierPerformance:
    """Serve the carrier towards one terminal from its paths: the first available path in priority order carries it.

    The terminal is served if any path is (ADR-E2EPS-015). When none is, the reason of the first path is reported.
    """
    if not paths:
        raise ValueError("a carrier needs at least one path")
    available = np.stack([path.available for path in paths], axis=-1)
    serving = np.argmax(available, axis=-1)
    served = carrier_available(available)

    def _pick(values: list[np.ndarray]) -> np.ndarray:
        return np.take_along_axis(np.stack(values, axis=-1), serving[..., None], axis=-1)[..., 0]

    return CarrierPerformance(
        serving_path=np.where(served, serving, NO_PATH_SERVING).astype(np.int64),
        capacity_bps=np.where(served, _pick([path.capacity_bps for path in paths]), 0.0),
        base_delay_s=np.where(served, _pick([path.base_delay_s for path in paths]), np.inf),
        delay_s=np.where(served, _pick([path.delay_s for path in paths]), np.inf),
        loss_rate=np.where(served, _pick([path.loss_rate for path in paths]), 1.0),
        available=served,
        reason=np.where(served, ReasonCode.OK, paths[0].reason).astype(np.int64),
        sinr_db=np.where(served, _pick([path.sinr_db for path in paths]), np.nan),
        margin_db=np.where(served, _pick([path.margin_db for path in paths]), np.nan),
        modcod_index=np.where(served, _pick([path.modcod_index for path in paths]), NO_MODCOD).astype(np.int64),
    )


def _stack_terminals(values: list[np.ndarray]) -> np.ndarray:
    return np.stack(values, axis=-1)


def evaluate_terminals(
    links: Sequence[CarrierPerformance], *, share: ArrayLike, demand_bps: ArrayLike, packet_bits: float
) -> TerminalPerformance:
    """Share the carrier's airtime among its terminals, each at its own serving-path capacity.

    ``links`` holds one ``evaluate_carrier`` result per terminal, in the order of ``share`` and ``demand_bps``
    (shape (terminals,) or (steps, terminals)). A terminal's queue is served at the rate the others leave free, so its
    delay is the serving path's propagation and processing plus M/M/1 queueing of its demand at that rate. Lost packets
    still use airtime, so goodput is the throughput times ``1 - loss_rate`` (ADR-E2EPS-024).
    """
    if not links:
        raise ValueError("a carrier needs at least one terminal")
    validate_shares(share)
    capacity = _stack_terminals([link.capacity_bps for link in links])
    demand = np.broadcast_to(np.asarray(demand_bps, dtype=np.float64), capacity.shape)
    airtime = share_airtime(capacity_bps=capacity, share=share, demand_bps=demand)
    queueing = queueing_delay_s(capacity_bps=airtime.available_rate_bps, load_bps=demand, packet_bits=packet_bits)
    available = _stack_terminals([link.available for link in links])
    loss = _stack_terminals([link.loss_rate for link in links])
    return TerminalPerformance(
        serving_path=_stack_terminals([link.serving_path for link in links]),
        capacity_bps=capacity,
        airtime_fraction=airtime.fraction,
        throughput_bps=airtime.throughput_bps,
        loss_rate=loss,
        goodput_bps=airtime.throughput_bps * (1.0 - loss),
        delay_s=np.where(available, _stack_terminals([link.base_delay_s for link in links]) + queueing, np.inf),
        available=available,
        reason=_stack_terminals([link.reason for link in links]),
        sinr_db=_stack_terminals([link.sinr_db for link in links]),
        margin_db=_stack_terminals([link.margin_db for link in links]),
        modcod_index=_stack_terminals([link.modcod_index for link in links]),
    )
