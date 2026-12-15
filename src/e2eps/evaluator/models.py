"""Inputs and outputs of the Performance & SLA Evaluator (numpy dataclasses; pydantic stays at the plan adaptor edge)."""

from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray

from e2eps_perf.modcod import ModcodTable
from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray

IntArray = NDArray[np.int64]


@dataclass(frozen=True)
class LinkSettings:
    """Static settings of a carrier shared by all its hops."""

    bandwidth_hz: float
    rolloff: float
    modcod_table: ModcodTable
    implementation_loss_db: float = 0.0
    packet_bits: float = 12_000.0


@dataclass(frozen=True, eq=False)
class PathInputs:
    """Per-step radio and geometry state of one carrier path. Arrays are (steps, hops) unless noted.

    ``regenerates_after`` and ``processing_s`` have shape (hops,) or (steps, hops); ``fault_active`` and
    ``offered_bps`` have shape (steps,). Unavailable hops are flagged in ``hop_up``.
    """

    carrier_w: FloatArray
    noise_w: FloatArray
    interference_w: FloatArray
    distance_m: FloatArray
    hop_up: BoolArray
    regenerates_after: BoolArray
    processing_s: FloatArray
    offered_bps: FloatArray
    fault_active: BoolArray = field(default_factory=lambda: np.zeros(1, dtype=np.bool_))


@dataclass(frozen=True, eq=False)
class PathPerformance:
    """Performance of one carrier path at each step, shape (steps,)."""

    sinr_db: FloatArray
    modcod_index: IntArray
    margin_db: FloatArray
    capacity_bps: FloatArray
    delay_s: FloatArray
    available: BoolArray
    reason: IntArray


@dataclass(frozen=True, eq=False)
class CarrierPerformance:
    """Performance of a carrier ID served by one or more overlapping beam paths, shape (steps,)."""

    serving_path: IntArray
    capacity_bps: FloatArray
    delay_s: FloatArray
    available: BoolArray
    reason: IntArray
