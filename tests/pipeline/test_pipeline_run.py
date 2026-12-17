import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from numpy.typing import ArrayLike

from e2eps.pipeline.run import run_simulation
from e2eps.plan.models import Plan, TimeBase
from e2eps.position.provider import NodeStates, keplerian_provider
from e2eps.scenario.models import Scenario
from e2eps.validation.violations import PlanRejectedError
from e2eps_perf.diagnostics import ReasonCode

GOLDEN = Path(__file__).parent / "golden"


def _load(name: str) -> dict[str, Any]:
    return json.loads((GOLDEN / name).read_text())


@pytest.fixture()
def golden_scenario() -> Scenario:
    return Scenario.model_validate(_load("scenario.json"))


@pytest.fixture()
def golden_plan() -> Plan:
    return Plan.model_validate(_load("plan.json"))


@pytest.fixture()
def golden_time_base() -> TimeBase:
    return TimeBase.model_validate(_load("time_base.json"))


def test_run_simulation_rejects_a_plan_outside_the_window(golden_plan: Plan, golden_scenario: Scenario) -> None:
    late = TimeBase(epoch_utc=datetime(2026, 1, 2, tzinfo=UTC), window_s=60.0, step_s=10.0)
    with pytest.raises(PlanRejectedError, match="no entry inside the run window") as error:
        run_simulation(golden_plan, golden_scenario, late)
    assert error.value.report.counts == {"no_entry_in_window": 1}


def test_run_simulation_rejects_geometry_violations_of_plan_paths(golden_scenario: Scenario, golden_time_base: TimeBase) -> None:
    data = _load("plan.json")
    data["entries"][1]["end_utc"] = "2026-01-01T00:05:00Z"
    data["entries"][2]["start_utc"] = "2026-01-01T00:00:00Z"
    data["entries"][0]["terminals"] = data["entries"][0]["terminals"][:1]
    data["entries"][0]["terminals"][0]["share"] = 1.0
    data["entries"][0]["beams"][0]["routes"] = data["entries"][0]["beams"][0]["routes"][:1]
    with pytest.raises(PlanRejectedError) as error:
        run_simulation(Plan.model_validate(data), golden_scenario, golden_time_base)
    report = error.value.report
    assert [(violation.rule.value, violation.element, violation.first_step) for violation in report.violations] == [
        ("scan_limit", "sat1->ut1 at sat1", 26),
        ("scan_limit", "ut2->sat2 at ut2", 0),
    ]


def test_run_simulation_assembles_carrier_runs(golden_plan: Plan, golden_scenario: Scenario, golden_time_base: TimeBase) -> None:
    result = run_simulation(golden_plan, golden_scenario, golden_time_base)
    assert result.offsets_s.size == 30
    assert [run.carrier_id for run in result.carriers] == ["c1", "c2"]
    c1, c2 = result.carriers
    assert c1.terminal_ids == ("ut1", "ut2")
    assert c1.entry_index.tolist() == [0] * 15 + [1] * 11 + [-1] * 4
    assert c1.scheduled[:, 0].tolist() == [True] * 26 + [False] * 4
    assert c1.scheduled[:, 1].tolist() == [True] * 15 + [False] * 15
    assert (c1.performance.reason[15:, 1] == int(ReasonCode.NOT_SCHEDULED)).all()
    assert c1.demand_bps[[0, 20], 0].tolist() == [300e6, 400e6]
    assert c1.performance.available[:5, 0].tolist() == [False, False, False, False, True]
    assert c1.reason_counts() == {"OK": 37, "HOP_DOWN": 4}
    assert c2.entry_index.tolist() == [-1] * 15 + [2] * 15
    assert c2.reason_counts() == {"OK": 15}
    assert result.kpis.validation is not None and result.kpis.validation.valid
    assert [record.carrier_id for record in result.kpis.carriers] == ["c1", "c2"]
    assert result.assets


def test_run_simulation_uses_the_given_position_provider(
    golden_plan: Plan, golden_scenario: Scenario, golden_time_base: TimeBase
) -> None:
    calls: list[tuple[str, ...]] = []
    kepler = keplerian_provider(golden_scenario, epoch_utc=golden_time_base.epoch_utc)

    def provider(node_ids: Sequence[str], *, offsets_s: ArrayLike) -> NodeStates:
        calls.append(tuple(node_ids))
        return kepler(node_ids, offsets_s=offsets_s)

    result = run_simulation(golden_plan, golden_scenario, golden_time_base, position_provider=provider, percentiles=(50.0,))
    assert calls
    assert result.kpis.percentiles == (50.0,)
    assert np.isfinite(result.kpis.run.available_fraction)


def test_run_simulation_flags_and_holds_a_slow_optical_link(golden_plan: Plan, golden_time_base: TimeBase) -> None:
    raw = _load("scenario.json")
    ogs = next(node for node in raw["nodes"] if node["id"] == "ogs1")
    ogs["optical_terminal"] = ogs["optical_terminal"] | {"data_rate_bps": 200e6}

    result = run_simulation(golden_plan, Scenario.model_validate(raw), golden_time_base)

    validation = result.kpis.validation
    assert validation is not None and validation.valid
    assert validation.counts.get("optical_capacity") == 1
    optical = [item for item in result.assets if item.key.port.startswith("optical:")]
    assert optical and all(item.capacity == 200e6 and item.used.max() <= 200e6 + 1e-6 for item in optical)
