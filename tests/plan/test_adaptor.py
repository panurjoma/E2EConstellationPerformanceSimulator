import logging
from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np
import pytest

from e2eps.plan.adaptor import (
    _entry_schedule,
    _path_topology,
    _terminal_schedule,
    carrier_step_index,
    node_power_w,
    plan_deltas_db,
    primary_link_power,
    regeneration_mask,
    schedule_plan,
    step_offsets_s,
    steps_in_interval,
)
from e2eps.plan.models import InterferenceMode, NodePath, Plan, PlanEntry, TimeBase

EPOCH = datetime(2026, 1, 1, tzinfo=UTC)
TIME_BASE = TimeBase(epoch_utc=EPOCH, window_s=60.0, step_s=10.0)


def _forward(terminal: str, *, sat: str = "sat1", gw: str = "gw1", gw_power: float = 50.0) -> dict[str, Any]:
    return {"nodes": [gw, sat, terminal], "tx_power_w": [gw_power, 10.0]}


def _entry(*, carrier_id: str = "c1", start_s: float = 0.0, end_s: float = 30.0, gw_power: float = 50.0) -> PlanEntry:
    """Forward carrier: two terminals share gw1->sat1 on beam b1; t1 also has a backup and an overlapping beam b2."""
    return PlanEntry.model_validate(
        {
            "carrier_id": carrier_id,
            "start_utc": EPOCH + timedelta(seconds=start_s),
            "end_utc": EPOCH + timedelta(seconds=end_s),
            "terminals": [
                {"terminal_id": "t1", "share": 0.6, "demand_bps": 5e6},
                {"terminal_id": "t2", "share": 0.4, "demand_bps": 2e6},
            ],
            "beams": [
                {
                    "beam_id": "b1",
                    "routes": [
                        {
                            "terminal_id": "t1",
                            "paths": [_forward("t1", gw_power=gw_power), _forward("t1", gw="gw2", gw_power=30.0)],
                        },
                        {"terminal_id": "t2", "paths": [_forward("t2", gw_power=gw_power)]},
                    ],
                },
                {
                    "beam_id": "b2",
                    "routes": [
                        {
                            "terminal_id": "t1",
                            "paths": [
                                {
                                    **_forward("t1", sat="sat2", gw_power=20.0),
                                    "interference": [{"tx_db": 0.5}, {"rx_db": 1.0}, {}],
                                }
                            ],
                        }
                    ],
                },
            ],
        }
    )


def test_step_offsets_cover_the_window_exclusive_of_its_end() -> None:
    assert step_offsets_s(window_s=60.0, step_s=10.0).tolist() == [0, 10, 20, 30, 40, 50]
    assert step_offsets_s(window_s=65.0, step_s=10.0).tolist() == [0, 10, 20, 30, 40, 50, 60]


def test_steps_in_interval_is_start_inclusive_end_exclusive() -> None:
    offsets = step_offsets_s(window_s=60.0, step_s=10.0)

    assert steps_in_interval(offsets, start_s=10.0, end_s=30.0).tolist() == [1, 2]
    assert steps_in_interval(offsets, start_s=-20.0, end_s=5.0).tolist() == [0]
    assert steps_in_interval(offsets, start_s=60.0, end_s=90.0).size == 0


def test_regeneration_mask_marks_hops_ending_at_regenerative_nodes() -> None:
    assert regeneration_mask(("gw1", "sat1", "sat2", "t1"), regenerative_nodes={"sat2"}).tolist() == [False, True, False]


def test_plan_deltas_map_node_sides_onto_hops() -> None:
    path = NodePath.model_validate(
        {
            "nodes": ["t1", "sat1", "sat2", "gw1"],
            "tx_power_w": [1.0, 1.0, 1.0],
            "interference": [{"tx_db": 1.0}, {"rx_db": 2.0}, {"tx_db": 3.0}, {"rx_db": 4.0}],
        }
    )

    tx, rx = plan_deltas_db(path)

    assert tx.tolist() == pytest.approx([1.0, np.nan, 3.0], nan_ok=True)
    assert rx.tolist() == pytest.approx([2.0, np.nan, 4.0], nan_ok=True)


def test_path_topology_marks_missing_deltas_as_nan() -> None:
    path = NodePath(nodes=("t1", "sat1", "gw1"), tx_power_w=(2.0, 20.0))

    topology = _path_topology(path, beam_id="b1", rank=1, regenerative_nodes={"sat1"})

    assert np.isnan(topology.tx_delta_db).all() and np.isnan(topology.rx_delta_db).all()
    assert topology.tx_delta_db.shape == (2,)
    assert topology.regenerates_after.tolist() == [True, False]
    assert topology.tx_power_w.tolist() == [2.0, 20.0]
    assert (topology.beam_id, topology.rank) == ("b1", 1)


def test_terminal_schedule_orders_beams_then_backups() -> None:
    schedule = _terminal_schedule(_entry(), terminal_id="t1", regenerative_nodes=set())

    assert [(path.beam_id, path.rank, path.nodes[0]) for path in schedule.paths] == [
        ("b1", 0, "gw1"),
        ("b1", 1, "gw2"),
        ("b2", 0, "gw1"),
    ]
    assert schedule.paths[2].tx_delta_db.tolist() == pytest.approx([0.5, np.nan], nan_ok=True)
    assert schedule.paths[2].rx_delta_db.tolist() == pytest.approx([1.0, np.nan], nan_ok=True)
    assert (schedule.share, schedule.demand_bps) == (0.6, 5e6)


def test_entry_schedule_keeps_terminal_order_and_shares() -> None:
    schedule = _entry_schedule(_entry(), entry_index=3, steps=np.array([0, 1]), regenerative_nodes=set())

    assert [terminal.terminal_id for terminal in schedule.terminals] == ["t1", "t2"]
    assert [len(terminal.paths) for terminal in schedule.terminals] == [3, 1]
    assert schedule.share.tolist() == pytest.approx([0.6, 0.4])
    assert schedule.demand_bps.tolist() == [5e6, 2e6]
    assert schedule.interference_mode is InterferenceMode.COMPUTED


def test_schedule_plan_resolves_steps_and_skips_entries_outside_the_window(caplog: pytest.LogCaptureFixture) -> None:
    plan = Plan(
        plan_id="p",
        design_id="d",
        entries=(_entry(), _entry(start_s=30.0, end_s=60.0), _entry(carrier_id="c2", start_s=100.0, end_s=200.0)),
    )

    with caplog.at_level(logging.WARNING, logger="e2eps.plan.adaptor"):
        schedules = schedule_plan(plan, time_base=TIME_BASE, regenerative_nodes={"sat1"})

    assert [(s.carrier_id, s.entry_index, s.steps.tolist()) for s in schedules] == [("c1", 0, [0, 1, 2]), ("c1", 1, [3, 4, 5])]
    assert schedules[0].terminals[0].paths[0].regenerates_after.tolist() == [True, False]
    assert "carrier c2" in caplog.text


def test_carrier_step_index_maps_steps_to_active_schedule() -> None:
    plan = Plan(
        plan_id="p", design_id="d", entries=(_entry(end_s=20.0), _entry(carrier_id="c2"), _entry(start_s=40.0, end_s=60.0))
    )
    schedules = schedule_plan(plan, time_base=TIME_BASE, regenerative_nodes=set())

    assert carrier_step_index(schedules, carrier_id="c1", step_count=6).tolist() == [0, 0, -1, -1, 2, 2]
    assert carrier_step_index(schedules, carrier_id="c2", step_count=6).tolist() == [1, 1, 1, -1, -1, -1]


def test_primary_link_power_counts_a_shared_feeder_link_once_and_ignores_backups() -> None:
    schedule = _entry_schedule(_entry(), entry_index=0, steps=np.array([0]), regenerative_nodes=set())

    assert primary_link_power(schedule) == {
        ("gw1", "sat1"): 50.0,
        ("sat1", "t1"): 10.0,
        ("sat1", "t2"): 10.0,
        ("gw1", "sat2"): 20.0,
        ("sat2", "t1"): 10.0,
    }


def test_node_power_couples_carriers_through_a_shared_gateway() -> None:
    plan = Plan(plan_id="p", design_id="d", entries=(_entry(), _entry(carrier_id="c2", start_s=10.0, end_s=60.0, gw_power=40.0)))
    schedules = schedule_plan(plan, time_base=TIME_BASE, regenerative_nodes=set())

    power = node_power_w(schedules, step_count=6)

    assert power["gw1"].tolist() == [70.0, 130.0, 130.0, 60.0, 60.0, 60.0]
    assert power["sat1"].tolist() == [20.0, 40.0, 40.0, 20.0, 20.0, 20.0]
    assert "gw2" not in power
