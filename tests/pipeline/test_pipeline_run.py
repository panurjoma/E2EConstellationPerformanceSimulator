import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from numpy.typing import ArrayLike

from e2eps.pipeline.run import check_references, reference_errors, run_simulation
from e2eps.plan.models import Plan, TimeBase
from e2eps.position.provider import NodeStates, keplerian_provider
from e2eps.scenario.models import Scenario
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


def test_reference_errors_lists_every_missing_reference(golden_scenario: Scenario) -> None:
    data = _load("plan.json")
    data["entries"][0]["carrier_id"] = "c9"
    routes = data["entries"][0]["beams"][0]["routes"]
    routes[0]["paths"][0]["nodes"] = ["gw9", "sat1", "ut1"]
    routes[1]["terminal_id"] = "ogs1"
    routes[1]["paths"][0]["nodes"] = ["gw1", "sat1", "ogs1"]
    data["entries"][0]["terminals"][1]["terminal_id"] = "ogs1"
    errors = reference_errors(Plan.model_validate(data), scenario=golden_scenario)
    assert errors == [
        "entry 0: unknown carrier c9",
        "entry 0: terminal ogs1 is not a user terminal of the scenario",
        "entry 0: unknown nodes gw9",
    ]
    with pytest.raises(ValueError, match="does not match scenario golden-pass: entry 0: unknown carrier c9"):
        check_references(Plan.model_validate(data), scenario=golden_scenario)


def test_check_references_accepts_the_golden_plan(golden_plan: Plan, golden_scenario: Scenario) -> None:
    assert reference_errors(golden_plan, scenario=golden_scenario) == []
    check_references(golden_plan, scenario=golden_scenario)


def test_run_simulation_rejects_a_plan_outside_the_window(golden_plan: Plan, golden_scenario: Scenario) -> None:
    late = TimeBase(epoch_utc=datetime(2026, 1, 2, tzinfo=UTC), window_s=60.0, step_s=10.0)
    with pytest.raises(ValueError, match="no entry inside the run window"):
        run_simulation(golden_plan, golden_scenario, late)


def test_run_simulation_assembles_carrier_runs(golden_plan: Plan, golden_scenario: Scenario, golden_time_base: TimeBase) -> None:
    result = run_simulation(golden_plan, golden_scenario, golden_time_base)
    assert result.offsets_s.size == 30
    assert [run.carrier_id for run in result.carriers] == ["c1", "c2"]
    c1, c2 = result.carriers
    assert c1.terminal_ids == ("ut1", "ut2")
    assert c1.entry_index.tolist() == [0] * 15 + [1] * 15
    assert c1.scheduled[:, 0].all()
    assert c1.scheduled[:, 1].tolist() == [True] * 15 + [False] * 15
    assert (c1.performance.reason[15:, 1] == int(ReasonCode.NOT_SCHEDULED)).all()
    assert c1.demand_bps[[0, 20], 0].tolist() == [300e6, 400e6]
    assert c1.reason_counts() == {"OK": 45}
    assert c2.reason_counts() == {"OK": 19, "HOP_DOWN": 11}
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
