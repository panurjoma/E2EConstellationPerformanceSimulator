import logging
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest

from e2eps.plan.adaptor import (
    _entry_schedule,
    _path_topology,
    carrier_step_index,
    regeneration_mask,
    schedule_plan,
    step_offsets_s,
    steps_in_interval,
)
from e2eps.plan.models import InterferenceMode, NodePath, Plan, PlanEntry, TimeBase

EPOCH = datetime(2026, 1, 1, tzinfo=UTC)
TIME_BASE = TimeBase(epoch_utc=EPOCH, window_s=60.0, step_s=10.0)


def _entry(*, carrier_id: str = "c1", start_s: float = 0.0, end_s: float = 30.0) -> PlanEntry:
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
                {"beam_id": "b1", "paths": [{"nodes": ["sat1", "sat2", "gw1"]}, {"nodes": ["sat1", "gw2"]}]},
                {"beam_id": "b2", "paths": [{"nodes": ["sat3", "gw1"], "interference_delta_db": [0.5, 1.0]}]},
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
    mask = regeneration_mask(("sat1", "sat2", "gw1"), regenerative_nodes={"sat2"})

    assert mask.tolist() == [False, True, False]


def test_path_topology_fills_missing_delta_with_zeros() -> None:
    topology = _path_topology(NodePath(nodes=("sat1", "gw1")), beam_id="b1", rank=1, regenerative_nodes={"sat1"})

    assert topology.interference_delta_db.tolist() == [0.0, 0.0]
    assert topology.regenerates_after.tolist() == [True, False]
    assert (topology.beam_id, topology.rank) == ("b1", 1)


def test_entry_schedule_flattens_beams_then_backups_in_priority_order() -> None:
    schedule = _entry_schedule(_entry(), entry_index=3, steps=np.array([0, 1]), regenerative_nodes=set())

    assert [(path.beam_id, path.rank) for path in schedule.paths] == [("b1", 0), ("b1", 1), ("b2", 0)]
    assert schedule.paths[2].interference_delta_db.tolist() == [0.5, 1.0]
    assert schedule.terminal_ids == ("t1", "t2")
    assert schedule.share.tolist() == pytest.approx([0.6, 0.4])
    assert schedule.offered_bps == pytest.approx(7e6)
    assert schedule.interference_mode is InterferenceMode.COMPUTED


def test_schedule_plan_resolves_steps_and_skips_entries_outside_the_window(caplog: pytest.LogCaptureFixture) -> None:
    plan = Plan(
        plan_id="p",
        design_id="d",
        entries=(_entry(), _entry(start_s=30.0, end_s=60.0), _entry(carrier_id="c2", start_s=100.0, end_s=200.0)),
    )

    with caplog.at_level(logging.WARNING, logger="e2eps.plan.adaptor"):
        schedules = schedule_plan(plan, time_base=TIME_BASE, regenerative_nodes={"sat2"})

    assert [(s.carrier_id, s.entry_index, s.steps.tolist()) for s in schedules] == [("c1", 0, [0, 1, 2]), ("c1", 1, [3, 4, 5])]
    assert schedules[0].paths[0].regenerates_after.tolist() == [False, True, False]
    assert "carrier c2" in caplog.text


def test_carrier_step_index_maps_steps_to_active_schedule() -> None:
    plan = Plan(
        plan_id="p", design_id="d", entries=(_entry(end_s=20.0), _entry(carrier_id="c2"), _entry(start_s=40.0, end_s=60.0))
    )
    schedules = schedule_plan(plan, time_base=TIME_BASE, regenerative_nodes=set())

    assert carrier_step_index(schedules, carrier_id="c1", step_count=6).tolist() == [0, 0, -1, -1, 2, 2]
    assert carrier_step_index(schedules, carrier_id="c2", step_count=6).tolist() == [1, 1, 1, -1, -1, -1]
