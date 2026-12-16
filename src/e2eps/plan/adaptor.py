"""Schedule a validated plan onto simulation steps as numpy topology arrays for the evaluator.

Radio values (carrier, noise, interference power) are added later by the Network State Builder; this adaptor only
resolves which entry, beams and paths are active at each step, their per-hop topology and the power each node
allocates to carriers (the coupling of ADR-E2EPS-016).
"""

import logging
from collections.abc import Collection, Sequence
from dataclasses import dataclass

import numpy as np

from e2eps.evaluator.models import IntArray
from e2eps.plan.models import InterferenceMode, NodePath, Plan, PlanEntry, TimeBase, seconds_since
from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class PathTopology:
    """One path in serving priority order; arrays have shape (hops,).

    ``tx_delta_db[i]`` and ``rx_delta_db[i]`` are the plan deltas at the transmit side of ``nodes[i]`` and the receive
    side of ``nodes[i + 1]``; NaN where the plan gives none (ADR-E2EPS-028).
    """

    beam_id: str
    rank: int
    nodes: tuple[str, ...]
    regenerates_after: BoolArray
    tx_power_w: FloatArray
    tx_delta_db: FloatArray
    rx_delta_db: FloatArray


@dataclass(frozen=True, eq=False)
class TerminalSchedule:
    """A terminal of a carrier with its paths: beams in plan order, then primary and backups within a beam."""

    terminal_id: str
    share: float
    demand_bps: float
    paths: tuple[PathTopology, ...]


@dataclass(frozen=True, eq=False)
class EntrySchedule:
    """A plan entry resolved onto the steps where it is active."""

    carrier_id: str
    entry_index: int
    steps: IntArray
    terminals: tuple[TerminalSchedule, ...]
    interference_mode: InterferenceMode

    @property
    def share(self) -> FloatArray:
        return np.array([terminal.share for terminal in self.terminals], dtype=np.float64)

    @property
    def demand_bps(self) -> FloatArray:
        return np.array([terminal.demand_bps for terminal in self.terminals], dtype=np.float64)


def step_offsets_s(*, window_s: float, step_s: float) -> FloatArray:
    """Offsets of every step from the epoch: ``k * step_s`` for ``k * step_s < window_s``."""
    return np.arange(int(np.ceil(window_s / step_s)), dtype=np.float64) * step_s


def steps_in_interval(offsets_s: FloatArray, *, start_s: float, end_s: float) -> IntArray:
    """Indices of the steps with ``start_s <= offset < end_s``."""
    return np.flatnonzero((offsets_s >= start_s) & (offsets_s < end_s)).astype(np.int64)


def regeneration_mask(nodes: Sequence[str], *, regenerative_nodes: Collection[str]) -> BoolArray:
    """Hop ``i`` ends at ``nodes[i + 1]``; it regenerates when that node is regenerative (ADR-E2EPS-017)."""
    return np.array([node in regenerative_nodes for node in nodes[1:]], dtype=np.bool_)


def plan_deltas_db(path: NodePath) -> tuple[FloatArray, FloatArray]:
    """Per-hop transmit-side and receive-side plan deltas in dB, shape (hops,); NaN where absent."""
    if path.interference is None:
        missing = np.full(path.hop_count, np.nan)
        return missing, missing.copy()

    def _values(values: Sequence[float | None]) -> FloatArray:
        return np.array([np.nan if value is None else value for value in values], dtype=np.float64)

    sides = path.interference
    return _values([side.tx_db for side in sides[:-1]]), _values([side.rx_db for side in sides[1:]])


def _path_topology(path: NodePath, *, beam_id: str, rank: int, regenerative_nodes: Collection[str]) -> PathTopology:
    tx_delta, rx_delta = plan_deltas_db(path)
    return PathTopology(
        beam_id=beam_id,
        rank=rank,
        nodes=path.nodes,
        regenerates_after=regeneration_mask(path.nodes, regenerative_nodes=regenerative_nodes),
        tx_power_w=np.array(path.tx_power_w, dtype=np.float64),
        tx_delta_db=tx_delta,
        rx_delta_db=rx_delta,
    )


def _terminal_schedule(entry: PlanEntry, *, terminal_id: str, regenerative_nodes: Collection[str]) -> TerminalSchedule:
    assignment = next(terminal for terminal in entry.terminals if terminal.terminal_id == terminal_id)
    return TerminalSchedule(
        terminal_id=terminal_id,
        share=assignment.share,
        demand_bps=assignment.demand_bps,
        paths=tuple(
            _path_topology(path, beam_id=beam.beam_id, rank=rank, regenerative_nodes=regenerative_nodes)
            for beam in entry.beams
            for route in beam.routes
            if route.terminal_id == terminal_id
            for rank, path in enumerate(route.paths)
        ),
    )


def _entry_schedule(entry: PlanEntry, *, entry_index: int, steps: IntArray, regenerative_nodes: Collection[str]) -> EntrySchedule:
    return EntrySchedule(
        carrier_id=entry.carrier_id,
        entry_index=entry_index,
        steps=steps,
        terminals=tuple(
            _terminal_schedule(entry, terminal_id=terminal.terminal_id, regenerative_nodes=regenerative_nodes)
            for terminal in entry.terminals
        ),
        interference_mode=entry.interference_mode,
    )


def schedule_plan(plan: Plan, *, time_base: TimeBase, regenerative_nodes: Collection[str]) -> list[EntrySchedule]:
    """Resolve every plan entry onto the run steps; entries with no step inside the window are skipped and logged."""
    offsets = step_offsets_s(window_s=time_base.window_s, step_s=time_base.step_s)
    schedules = []
    for index, entry in enumerate(plan.entries):
        steps = steps_in_interval(
            offsets,
            start_s=seconds_since(time_base.epoch_utc, entry.start_utc),
            end_s=seconds_since(time_base.epoch_utc, entry.end_utc),
        )
        if steps.size == 0:
            LOGGER.warning("plan %s entry %d (carrier %s) has no step in the run window", plan.plan_id, index, entry.carrier_id)
            continue
        schedules.append(_entry_schedule(entry, entry_index=index, steps=steps, regenerative_nodes=regenerative_nodes))
    return schedules


def carrier_step_index(schedules: Sequence[EntrySchedule], *, carrier_id: str, step_count: int) -> IntArray:
    """For each step, the position in ``schedules`` of the carrier's active entry, or -1 when the carrier is idle."""
    index = np.full(step_count, -1, dtype=np.int64)
    for position, schedule in enumerate(schedules):
        if schedule.carrier_id == carrier_id:
            index[schedule.steps] = position
    return index


def primary_link_power(schedule: EntrySchedule) -> dict[tuple[str, str], float]:
    """Transmit power of every (transmitter, receiver) link on a primary path; a link shared by terminals counts once."""
    power: dict[tuple[str, str], float] = {}
    for terminal in schedule.terminals:
        for path in terminal.paths:
            if path.rank == 0:
                for transmitter, receiver, watts in zip(path.nodes[:-1], path.nodes[1:], path.tx_power_w, strict=True):
                    power[(transmitter, receiver)] = float(watts)
    return power


def node_power_w(schedules: Sequence[EntrySchedule], *, step_count: int) -> dict[str, FloatArray]:
    """Power each transmitting node allocates to carriers at each step, shape (steps,), summed over carriers.

    Overlapping beams transmit at once, so every beam's primary path counts; backups only replace a failed primary.
    Gateways carrying several feeder signals and satellites serving several beams are coupled through this sum.
    """
    total: dict[str, FloatArray] = {}
    for schedule in schedules:
        for (transmitter, _), watts in primary_link_power(schedule).items():
            total.setdefault(transmitter, np.zeros(step_count))[schedule.steps] += watts
    return total
