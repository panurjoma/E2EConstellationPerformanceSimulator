"""Evaluate one carrier path over all steps with the e2eps-perf primitives."""

import numpy as np

from e2eps.evaluator.models import IntArray, LinkSettings, PathInputs, PathPerformance
from e2eps_perf.delay import path_delay_s, propagation_delay_s, queueing_delay_s
from e2eps_perf.diagnostics import log_reason_summary, service_reason
from e2eps_perf.modcod import NO_MODCOD, bits_per_symbol_of, link_margin_db, select_modcod
from e2eps_perf.sinr import combine_frame_error, hop_sinr_linear, segment_sinr
from e2eps_perf.throughput import capacity_bps, path_bottleneck_bps
from e2eps_perf.units import FloatArray, linear_to_db


def _bottleneck_index(index: IntArray, valid: np.ndarray) -> IntArray:
    """Lowest MODCOD index over the valid regenerative segments of each step."""
    return np.where(valid, index, np.iinfo(np.int64).max).min(axis=-1)


def _path_loss_rate(node_loss: FloatArray, *, steps_shape: tuple[int, ...]) -> FloatArray:
    """Combine independent per-node loss probabilities into the path loss of each step (ADR-E2EPS-024)."""
    loss = np.asarray(node_loss, dtype=np.float64)
    if np.any((loss < 0.0) | (loss > 1.0)):
        raise ValueError("node_loss must be probabilities in [0, 1]")
    return np.broadcast_to(combine_frame_error(loss), steps_shape)


def evaluate_path(inputs: PathInputs, *, settings: LinkSettings) -> PathPerformance:
    """Return SINR, MODCOD, margin, capacity, delay, availability and reason of a path at each step.

    A regenerative node splits the path into independent segments; the reported SINR, MODCOD and margin are those of
    the worst segment and the capacity is the bottleneck segment (ADR-E2EPS-017), capped by ``capacity_cap_bps``
    (ADR-E2EPS-027). Queueing uses the offered load.
    """
    hop = np.where(
        inputs.hop_up,
        hop_sinr_linear(carrier_w=inputs.carrier_w, noise_w=inputs.noise_w, interference_w=inputs.interference_w),
        0.0,
    )
    regenerates = np.broadcast_to(inputs.regenerates_after, hop.shape)
    segments = segment_sinr(hop, regenerates_after=regenerates)
    sinr_db = linear_to_db(segments.sinr)
    index = select_modcod(sinr_db, table=settings.modcod_table, implementation_loss_db=settings.implementation_loss_db)
    margin = link_margin_db(
        sinr_db, table=settings.modcod_table, index=index, implementation_loss_db=settings.implementation_loss_db
    )
    segment_capacity = capacity_bps(
        bandwidth_hz=settings.bandwidth_hz,
        rolloff=settings.rolloff,
        bits_per_symbol=bits_per_symbol_of(index, table=settings.modcod_table),
    )
    fault = np.broadcast_to(inputs.fault_active, hop.shape[:-1])
    cap = np.broadcast_to(np.asarray(inputs.capacity_cap_bps, dtype=np.float64), hop.shape).min(axis=-1)
    path_capacity = np.where(fault, 0.0, np.minimum(path_bottleneck_bps(segment_capacity, valid=segments.valid), cap))
    path_index = _bottleneck_index(index, segments.valid)
    queueing = queueing_delay_s(capacity_bps=path_capacity, load_bps=inputs.offered_bps, packet_bits=settings.packet_bits)
    base_delay = path_delay_s(propagation_delay_s(inputs.distance_m), processing_s=inputs.processing_s, queueing_s=0.0)
    reason = service_reason(
        path_exists=np.ones(fault.shape, dtype=np.bool_),
        fault_active=fault,
        hop_down=~inputs.hop_up.all(axis=-1),
        modcod_found=path_index != NO_MODCOD,
    )
    log_reason_summary(reason, context="evaluate_path")
    return PathPerformance(
        sinr_db=np.where(segments.valid, sinr_db, np.inf).min(axis=-1),
        modcod_index=path_index,
        margin_db=np.where(segments.valid, margin, np.inf).min(axis=-1),
        capacity_bps=path_capacity,
        base_delay_s=base_delay,
        delay_s=base_delay + queueing,
        loss_rate=_path_loss_rate(inputs.node_loss, steps_shape=fault.shape),
        available=path_capacity > 0.0,
        reason=reason,
    )
