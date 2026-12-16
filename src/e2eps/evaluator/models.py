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
    ``offered_bps`` have shape (steps,). Unavailable hops are flagged in ``hop_up``. ``node_loss`` is the packet loss
    probability of each path node from the scenario, shape (nodes,) or (steps, nodes) (ADR-E2EPS-024).
    ``capacity_cap_bps`` caps the path capacity per hop, shape (hops,) or (steps, hops): an optical hop's data rate
    (ADR-E2EPS-027); ``inf`` leaves the hop uncapped.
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
    node_loss: FloatArray = field(default_factory=lambda: np.zeros(1))
    capacity_cap_bps: FloatArray = field(default_factory=lambda: np.full(1, np.inf))


@dataclass(frozen=True, eq=False)
class PathPerformance:
    """Performance of one carrier path at each step, shape (steps,).

    ``base_delay_s`` is propagation plus processing; ``delay_s`` adds M/M/1 queueing of the path's offered load.
    ``loss_rate`` combines the independent node losses: ``1 - prod(1 - node_loss)``.
    """

    sinr_db: FloatArray
    modcod_index: IntArray
    margin_db: FloatArray
    capacity_bps: FloatArray
    base_delay_s: FloatArray
    delay_s: FloatArray
    loss_rate: FloatArray
    available: BoolArray
    reason: IntArray


@dataclass(frozen=True, eq=False)
class CarrierPerformance:
    """The carrier towards one terminal, served by the first available of its paths (overlapping beams, backups).

    Arrays have shape (steps,). ``capacity_bps`` is the rate with the whole carrier at the serving path's MODCOD;
    ``loss_rate`` is the serving path's loss, 1 when no path serves. ``sinr_db``, ``margin_db`` and ``modcod_index``
    are the serving path's; NaN (index -1) when no path serves.
    """

    serving_path: IntArray
    capacity_bps: FloatArray
    base_delay_s: FloatArray
    delay_s: FloatArray
    loss_rate: FloatArray
    available: BoolArray
    reason: IntArray
    sinr_db: FloatArray
    margin_db: FloatArray
    modcod_index: IntArray


@dataclass(frozen=True, eq=False)
class TerminalPerformance:
    """Performance of every terminal of a carrier after airtime contention, shape (steps, terminals).

    ``capacity_bps`` is each terminal's rate with the whole carrier, ``airtime_fraction`` the share of carrier time it
    uses and ``throughput_bps`` what it receives; ``delay_s`` includes the terminal's queueing (ADR-E2EPS-023).
    ``goodput_bps`` is the throughput delivered after the serving path's ``loss_rate`` (ADR-E2EPS-024).
    ``sinr_db``, ``margin_db`` and ``modcod_index`` are the serving path's (NaN or -1 when unserved).
    """

    serving_path: IntArray
    capacity_bps: FloatArray
    airtime_fraction: FloatArray
    throughput_bps: FloatArray
    loss_rate: FloatArray
    goodput_bps: FloatArray
    delay_s: FloatArray
    available: BoolArray
    reason: IntArray
    sinr_db: FloatArray
    margin_db: FloatArray
    modcod_index: IntArray

    @property
    def carrier_throughput_bps(self) -> FloatArray:
        """Total throughput delivered by the carrier at each step, shape (steps,)."""
        return self.throughput_bps.sum(axis=-1)

    @property
    def carrier_goodput_bps(self) -> FloatArray:
        """Total goodput delivered by the carrier at each step, shape (steps,)."""
        return self.goodput_bps.sum(axis=-1)
