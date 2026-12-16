"""Run-length assembly of per-entry evaluator outputs (pure numpy, ADR-E2EPS-031).

A carrier's plan entries cover disjoint steps and may serve different terminals. Its run arrays have shape
(run steps, members) over every terminal the carrier serves in any entry; terminal-steps outside its entries take
``UNSCHEDULED_FILL`` and are marked unscheduled.
"""

from collections.abc import Sequence
from dataclasses import dataclass, fields
from typing import Any

import numpy as np
from numpy.typing import ArrayLike

from e2eps.evaluator.carrier import NO_MODCOD, NO_PATH_SERVING
from e2eps.evaluator.models import IntArray, TerminalPerformance
from e2eps_perf.diagnostics import ReasonCode
from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray

UNSCHEDULED_FILL: dict[str, Any] = {
    "serving_path": NO_PATH_SERVING,
    "capacity_bps": 0.0,
    "airtime_fraction": 0.0,
    "throughput_bps": 0.0,
    "loss_rate": np.nan,
    "goodput_bps": 0.0,
    "delay_s": np.nan,
    "available": False,
    "reason": int(ReasonCode.NOT_SCHEDULED),
    "sinr_db": np.nan,
    "margin_db": np.nan,
    "modcod_index": NO_MODCOD,
}


@dataclass(frozen=True, eq=False)
class EntryBlock:
    """One plan entry's evaluator output, shape (entry steps, entry terminals), with its run steps, terminal IDs and
    demand (shape (entry terminals,))."""

    entry_index: int
    steps: IntArray
    terminal_ids: tuple[str, ...]
    performance: TerminalPerformance
    demand_bps: FloatArray


def member_ids(blocks: Sequence[EntryBlock]) -> tuple[str, ...]:
    """Terminal IDs of all entries in order of first appearance."""
    return tuple(dict.fromkeys(terminal for block in blocks for terminal in block.terminal_ids))


def scatter(values: ArrayLike, *, steps: IntArray, columns: IntArray, out: np.ndarray) -> None:
    """Write ``values`` (broadcast to (len(steps), len(columns))) into ``out`` at those rows and columns, in place."""
    out[np.ix_(steps, columns)] = values


def _columns(block: EntryBlock, *, members: tuple[str, ...]) -> IntArray:
    return np.array([members.index(terminal) for terminal in block.terminal_ids], dtype=np.int64)


def _check_blocks(blocks: Sequence[EntryBlock]) -> None:
    if not blocks:
        raise ValueError("a carrier run needs at least one entry")


def run_performance(blocks: Sequence[EntryBlock], *, members: tuple[str, ...], step_count: int) -> TerminalPerformance:
    """Run-length ``TerminalPerformance`` of a carrier, shape (step_count, members), with ``UNSCHEDULED_FILL`` elsewhere."""
    _check_blocks(blocks)
    shape = (step_count, len(members))
    arrays = {
        field.name: np.full(shape, UNSCHEDULED_FILL[field.name], dtype=getattr(blocks[0].performance, field.name).dtype)
        for field in fields(TerminalPerformance)
    }
    for block in blocks:
        columns = _columns(block, members=members)
        for name, out in arrays.items():
            scatter(getattr(block.performance, name), steps=block.steps, columns=columns, out=out)
    return TerminalPerformance(**arrays)


def run_scheduled(blocks: Sequence[EntryBlock], *, members: tuple[str, ...], step_count: int) -> BoolArray:
    """Steps at which each member is assigned to the carrier, shape (step_count, members)."""
    scheduled = np.zeros((step_count, len(members)), dtype=np.bool_)
    for block in blocks:
        scatter(True, steps=block.steps, columns=_columns(block, members=members), out=scheduled)
    return scheduled


def run_demand(blocks: Sequence[EntryBlock], *, members: tuple[str, ...], step_count: int) -> FloatArray:
    """Demand of each member at each step, shape (step_count, members); 0 where unscheduled."""
    demand = np.zeros((step_count, len(members)), dtype=np.float64)
    for block in blocks:
        scatter(block.demand_bps, steps=block.steps, columns=_columns(block, members=members), out=demand)
    return demand


def run_entry_index(blocks: Sequence[EntryBlock], *, step_count: int) -> IntArray:
    """Plan entry index active at each step, shape (step_count,); -1 when the carrier is idle."""
    index = np.full(step_count, -1, dtype=np.int64)
    for block in blocks:
        index[block.steps] = block.entry_index
    return index
