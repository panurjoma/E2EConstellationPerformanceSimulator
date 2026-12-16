from dataclasses import fields

import numpy as np
import pytest

from e2eps.evaluator.models import TerminalPerformance
from e2eps.pipeline.assembly import (
    UNSCHEDULED_FILL,
    EntryBlock,
    _check_blocks,
    _columns,
    member_ids,
    run_demand,
    run_entry_index,
    run_performance,
    run_scheduled,
    scatter,
)
from e2eps_perf.diagnostics import ReasonCode


def _performance(*, steps: int, terminals: int, value: float) -> TerminalPerformance:
    shape = (steps, terminals)
    floats = np.full(shape, value)
    ints = np.zeros(shape, dtype=np.int64)
    return TerminalPerformance(
        serving_path=ints,
        capacity_bps=floats,
        airtime_fraction=floats,
        throughput_bps=floats,
        loss_rate=floats,
        goodput_bps=floats,
        delay_s=floats,
        available=np.ones(shape, dtype=np.bool_),
        reason=np.full(shape, int(ReasonCode.OK)),
        sinr_db=floats,
        margin_db=floats,
        modcod_index=ints,
    )


def _block(*, entry_index: int, steps: list[int], terminal_ids: tuple[str, ...], value: float) -> EntryBlock:
    return EntryBlock(
        entry_index=entry_index,
        steps=np.array(steps),
        terminal_ids=terminal_ids,
        performance=_performance(steps=len(steps), terminals=len(terminal_ids), value=value),
        demand_bps=np.full(len(terminal_ids), value * 10),
    )


@pytest.fixture()
def blocks() -> list[EntryBlock]:
    return [
        _block(entry_index=0, steps=[0, 1], terminal_ids=("ut1", "ut2"), value=1.0),
        _block(entry_index=2, steps=[3], terminal_ids=("ut3", "ut1"), value=2.0),
    ]


def test_member_ids_keeps_first_appearance_order(blocks: list[EntryBlock]) -> None:
    assert member_ids(blocks) == ("ut1", "ut2", "ut3")


def test_scatter_writes_rows_and_columns_in_place() -> None:
    out = np.zeros((3, 3))
    scatter([[1.0, 2.0]], steps=np.array([0, 2]), columns=np.array([2, 0]), out=out)
    assert out.tolist() == [[2.0, 0.0, 1.0], [0.0, 0.0, 0.0], [2.0, 0.0, 1.0]]


def test_columns_maps_entry_terminals_to_member_columns(blocks: list[EntryBlock]) -> None:
    assert _columns(blocks[1], members=("ut1", "ut2", "ut3")).tolist() == [2, 0]


def test_check_blocks_rejects_an_empty_carrier() -> None:
    with pytest.raises(ValueError, match="at least one entry"):
        _check_blocks([])
    with pytest.raises(ValueError, match="at least one entry"):
        run_performance([], members=(), step_count=1)


def test_fill_covers_every_performance_field() -> None:
    assert set(UNSCHEDULED_FILL) == {field.name for field in fields(TerminalPerformance)}


def test_run_performance_scatters_entries_and_fills_the_rest(blocks: list[EntryBlock]) -> None:
    run = run_performance(blocks, members=("ut1", "ut2", "ut3"), step_count=4)
    assert run.throughput_bps.tolist() == [[1.0, 1.0, 0.0], [1.0, 1.0, 0.0], [0.0, 0.0, 0.0], [2.0, 0.0, 2.0]]
    assert run.reason[2].tolist() == [int(ReasonCode.NOT_SCHEDULED)] * 3
    assert run.reason[3].tolist() == [int(ReasonCode.OK), int(ReasonCode.NOT_SCHEDULED), int(ReasonCode.OK)]
    assert run.serving_path[2].tolist() == [-1, -1, -1]
    assert np.isnan(run.delay_s[2]).all()
    assert not run.available[2].any()
    assert run.modcod_index.dtype == np.int64


def test_run_scheduled_demand_and_entry_index(blocks: list[EntryBlock]) -> None:
    members = ("ut1", "ut2", "ut3")
    scheduled = run_scheduled(blocks, members=members, step_count=4)
    assert scheduled.tolist() == [[True, True, False], [True, True, False], [False] * 3, [True, False, True]]
    demand = run_demand(blocks, members=members, step_count=4)
    assert demand[:, 0].tolist() == [10.0, 10.0, 0.0, 20.0]
    assert run_entry_index(blocks, step_count=4).tolist() == [0, 0, -1, 2]
