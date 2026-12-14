"""Schedule a validated plan onto simulation steps as numpy topology arrays for the evaluator.

Radio values (carrier, noise, interference power) are added later by the Network State Builder; this adaptor only
resolves which entry, beams and paths are active at each step and their per-hop topology.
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
    """One beam path in serving priority order; arrays have shape (hops,)."""

    beam_id: str
    rank: int
    nodes: tuple[str, ...]
    regenerates_after: BoolArray
    interference_delta_db: FloatArray


@dataclass(frozen=True, eq=False)
class EntrySchedule:
    """A plan entry resolved onto the steps where it is active.

    ``paths`` lists the beams in plan order and, within a beam, the primary then backup paths. ``share`` and
    ``demand_bps`` have shape (terminals,).
    """

    carrier_id: str
    entry_index: int
    steps: IntArray
    paths: tuple[PathTopology, ...]
    terminal_ids: tuple[str, ...]
    share: FloatArray
    demand_bps: FloatArray
    interference_mode: InterferenceMode

    @property
    def offered_bps(self) -> float:
        """Total load offered to the carrier by its terminals."""
        return float(self.demand_bps.sum())


def step_offsets_s(*, window_s: float, step_s: float) -> FloatArray:
    """Offsets of every step from the epoch: ``k * step_s`` for ``k * step_s < window_s``."""
    return np.arange(int(np.ceil(window_s / step_s)), dtype=np.float64) * step_s


def steps_in_interval(offsets_s: FloatArray, *, start_s: float, end_s: float) -> IntArray:
    """Indices of the steps with ``start_s <= offset < end_s``."""
    return np.flatnonzero((offsets_s >= start_s) & (offsets_s < end_s)).astype(np.int64)


def regeneration_mask(nodes: Sequence[str], *, regenerative_nodes: Collection[str]) -> BoolArray:
    """Hop ``i`` ends at ``nodes[i]``; it regenerates when that node is regenerative (ADR-E2EPS-017)."""
    return np.array([node in regenerative_nodes for node in nodes], dtype=np.bool_)


def _path_topology(path: NodePath, *, beam_id: str, rank: int, regenerative_nodes: Collection[str]) -> PathTopology:
    delta = path.interference_delta_db if path.interference_delta_db is not None else (0.0,) * len(path.nodes)
    return PathTopology(
        beam_id=beam_id,
        rank=rank,
        nodes=path.nodes,
        regenerates_after=regeneration_mask(path.nodes, regenerative_nodes=regenerative_nodes),
        interference_delta_db=np.array(delta, dtype=np.float64),
    )


def _entry_schedule(entry: PlanEntry, *, entry_index: int, steps: IntArray, regenerative_nodes: Collection[str]) -> EntrySchedule:
    return EntrySchedule(
        carrier_id=entry.carrier_id,
        entry_index=entry_index,
        steps=steps,
        paths=tuple(
            _path_topology(path, beam_id=beam.beam_id, rank=rank, regenerative_nodes=regenerative_nodes)
            for beam in entry.beams
            for rank, path in enumerate(beam.paths)
        ),
        terminal_ids=tuple(terminal.terminal_id for terminal in entry.terminals),
        share=np.array([terminal.share for terminal in entry.terminals], dtype=np.float64),
        demand_bps=np.array([terminal.demand_bps for terminal in entry.terminals], dtype=np.float64),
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
