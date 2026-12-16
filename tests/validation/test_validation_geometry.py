import json
from pathlib import Path

import numpy as np
import pytest

from e2eps.plan.adaptor import EntrySchedule, PathTopology, TerminalSchedule, schedule_plan, step_offsets_s
from e2eps.plan.models import InterferenceMode, Plan, TimeBase
from e2eps.position.hops import HopGeometry
from e2eps.position.provider import keplerian_provider
from e2eps.scenario.models import Scenario
from e2eps.validation.geometry import _worst_deg, geometry_violations, link_geometry_violations, primary_links, step_violation
from e2eps.validation.violations import Rule, Tier

GOLDEN = Path(__file__).parents[1] / "pipeline" / "golden"
DEG = np.pi / 180


def _path(*nodes: str, rank: int = 0) -> PathTopology:
    hops = len(nodes) - 1
    return PathTopology(
        beam_id="b1",
        rank=rank,
        nodes=nodes,
        tx_power_w=np.ones(hops),
        tx_delta_db=np.full(hops, np.nan),
        rx_delta_db=np.full(hops, np.nan),
    )


def _geometry(*, elevation_deg: list[float], los: list[bool] | None = None, off_axis_deg: float = 0.0) -> HopGeometry:
    steps = len(elevation_deg)
    return HopGeometry(
        distance_m=np.full((steps, 1), 1_200e3),
        elevation_rad=np.array(elevation_deg)[:, None] * DEG,
        line_of_sight=np.array(los if los is not None else [True] * steps)[:, None],
        tx_off_axis_rad=np.full((steps, 1), off_axis_deg * DEG),
        rx_off_axis_rad=np.full((steps, 1), off_axis_deg * DEG),
    )


def test_primary_links_dedupe_primary_hops_and_skip_backups() -> None:
    schedule = EntrySchedule(
        carrier_id="c1",
        entry_index=0,
        steps=np.arange(2),
        terminals=(
            TerminalSchedule(
                terminal_id="ut1",
                share=0.5,
                demand_bps=1e6,
                paths=(_path("gw1", "sat1", "ut1"), _path("ogs1", "sat2", "ut1", rank=1)),
            ),
            TerminalSchedule(terminal_id="ut2", share=0.5, demand_bps=1e6, paths=(_path("gw1", "sat1", "ut2"),)),
        ),
        interference_mode=InterferenceMode.DELTA_ONLY,
    )
    assert primary_links(schedule) == (("gw1", "sat1"), ("sat1", "ut1"), ("sat1", "ut2"))


def test_worst_deg_takes_the_extreme_failing_value() -> None:
    measured = np.array([10.0, 20.0, 30.0]) * DEG
    failing = np.array([True, True, False])
    assert _worst_deg(measured, failing=failing, largest=False) == pytest.approx(10.0)
    assert _worst_deg(measured, failing=failing, largest=True) == pytest.approx(20.0)


def test_step_violation_summarises_failing_steps() -> None:
    common = {"steps": np.array([5, 6, 7]), "element": "a->b", "entry_index": 1, "what": "fails"}
    assert step_violation(Rule.LINE_OF_SIGHT, failing=np.zeros(3, dtype=bool), **common) == []  # type: ignore[arg-type]
    (violation,) = step_violation(Rule.SCAN_LIMIT, failing=np.array([False, True, True]), measured=61.0, limit=60.0, **common)  # type: ignore[arg-type]
    assert (violation.tier, violation.first_step, violation.step_count, violation.measured) == (Tier.GEOMETRY, 6, 2, 61.0)
    assert violation.message == "entry 1: a->b fails at 2 steps from step 6 (worst 61.00 deg, limit 60.00 deg)"
    (plain,) = step_violation(Rule.LINE_OF_SIGHT, failing=np.array([True, False, False]), **common)  # type: ignore[arg-type]
    assert plain.message == "entry 1: a->b fails at 1 steps from step 5"


def test_link_geometry_violations_line_of_sight_and_elevation(scenario: Scenario) -> None:
    geometry = _geometry(elevation_deg=[5.0, 8.0, 20.0, -1.0], los=[True, True, True, False])
    violations = link_geometry_violations("gw1", "sat1", scenario=scenario, geometry=geometry, steps=np.arange(4), entry_index=0)
    assert [(v.rule, v.first_step, v.step_count) for v in violations] == [(Rule.LINE_OF_SIGHT, 3, 1), (Rule.MIN_ELEVATION, 0, 2)]
    assert violations[1].measured == pytest.approx(5.0)
    assert violations[1].limit == pytest.approx(10.0)


def test_link_geometry_violations_scan_limit_at_each_phased_array_end(scenario: Scenario) -> None:
    geometry = _geometry(elevation_deg=[30.0, 30.0], off_axis_deg=65.0)
    violations = link_geometry_violations("sat1", "ut2", scenario=scenario, geometry=geometry, steps=np.arange(2), entry_index=0)
    assert [(v.rule, v.element, v.limit) for v in violations] == [
        (Rule.SCAN_LIMIT, "sat1->ut2 at sat1", 60.0),
        (Rule.SCAN_LIMIT, "sat1->ut2 at ut2", 60.0),
    ]
    assert [v.measured for v in violations] == pytest.approx([65.0, 65.0])


def test_link_geometry_violations_ignore_scan_for_dishes_and_optical_hops(scenario: Scenario) -> None:
    geometry = _geometry(elevation_deg=[30.0], off_axis_deg=80.0)
    assert link_geometry_violations("gw1", "sat1", scenario=scenario, geometry=geometry, steps=np.arange(1), entry_index=0) == []
    assert link_geometry_violations("ogs1", "sat1", scenario=scenario, geometry=geometry, steps=np.arange(1), entry_index=0) == []


def test_geometry_violations_over_the_golden_pass() -> None:
    scenario = Scenario.model_validate_json((GOLDEN / "scenario.json").read_text())
    time_base = TimeBase.model_validate_json((GOLDEN / "time_base.json").read_text())
    data = json.loads((GOLDEN / "plan.json").read_text())
    offsets = step_offsets_s(window_s=time_base.window_s, step_s=time_base.step_s)
    provider = keplerian_provider(scenario, epoch_utc=time_base.epoch_utc)
    valid = schedule_plan(Plan.model_validate(data), time_base=time_base)
    assert geometry_violations(valid, scenario=scenario, provider=provider, offsets_s=offsets) == []
    data["entries"][1]["end_utc"] = "2026-01-01T00:05:00Z"
    late = schedule_plan(Plan.model_validate(data), time_base=time_base)
    (violation,) = geometry_violations(late, scenario=scenario, provider=provider, offsets_s=offsets)
    assert (violation.rule, violation.entry_index, violation.first_step, violation.step_count) == (Rule.SCAN_LIMIT, 1, 26, 4)
    assert violation.measured is not None and violation.measured > 40.0
