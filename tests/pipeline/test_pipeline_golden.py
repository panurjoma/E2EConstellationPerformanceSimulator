"""Golden end-to-end run: a two-satellite pass over four ground nodes that passes the Constraint Validator (backup path
while the optical feeder is out of range, power-limited user antenna flagged by tier 2, terminal moving from one carrier
to another). Regenerate the snapshot with ``E2EPS_UPDATE_GOLDEN=1``."""

import json
import math
import os
from pathlib import Path
from typing import Any

import pytest

from e2eps.pipeline.run import SimulationResult, run_simulation
from e2eps.plan.models import Plan, TimeBase
from e2eps.scenario.models import Scenario

GOLDEN = Path(__file__).parent / "golden"
SNAPSHOT = GOLDEN / "kpi_report.json"


def _close(actual: Any, expected: Any, *, path: str = "$") -> list[str]:
    """Paths where two JSON values differ: floats compare with rel 1e-9 and NaN equals NaN."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        if actual.keys() != expected.keys():
            return [f"{path}: keys {sorted(actual)} != {sorted(expected)}"]
        return [error for key in expected for error in _close(actual[key], expected[key], path=f"{path}.{key}")]
    if isinstance(expected, list) and isinstance(actual, list):
        if len(actual) != len(expected):
            return [f"{path}: length {len(actual)} != {len(expected)}"]
        return [
            error for i, (a, e) in enumerate(zip(actual, expected, strict=True)) for error in _close(a, e, path=f"{path}[{i}]")
        ]
    if isinstance(expected, float) and isinstance(actual, int | float) and not isinstance(actual, bool):
        if math.isnan(expected) and math.isnan(actual):
            return []
        return [] if math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-12) else [f"{path}: {actual} != {expected}"]
    same = type(actual) is type(expected) and actual == expected
    return [] if same else [f"{path}: {actual!r} != {expected!r}"]


def test_close_compares_nested_json_with_tolerance() -> None:
    assert _close({"a": [1.0, math.nan, "x"]}, {"a": [1.0 + 1e-12, math.nan, "x"]}) == []
    assert _close({"a": 1.0}, {"b": 1.0}) == ["$: keys ['a'] != ['b']"]
    assert _close([1], [1, 2]) == ["$: length 1 != 2"]
    assert _close({"a": [2.0]}, {"a": [1.0]}) == ["$.a[0]: 2.0 != 1.0"]
    assert _close(True, 1.0) == ["$: True != 1.0"]
    assert _close("x", "y") == ["$: 'x' != 'y'"]


@pytest.fixture(scope="module")
def result() -> SimulationResult:
    return run_simulation(
        Plan.model_validate_json((GOLDEN / "plan.json").read_text()),
        Scenario.model_validate_json((GOLDEN / "scenario.json").read_text()),
        TimeBase.model_validate_json((GOLDEN / "time_base.json").read_text()),
    )


def test_golden_kpi_report_matches_snapshot(result: SimulationResult) -> None:
    actual = json.loads(result.kpis.model_dump_json())
    if os.environ.get("E2EPS_UPDATE_GOLDEN") == "1":  # pragma: no cover
        SNAPSHOT.write_text(result.kpis.model_dump_json(indent=2) + "\n")
        pytest.skip("golden snapshot regenerated")
    assert _close(actual, json.loads(SNAPSHOT.read_text())) == []


def test_golden_run_invariants(result: SimulationResult) -> None:
    for carrier in result.carriers:
        performance = carrier.performance
        served = performance.serving_path >= 0
        assert (performance.throughput_bps <= carrier.demand_bps + 1e-6).all()
        assert (performance.goodput_bps <= performance.throughput_bps + 1e-6).all()
        assert (performance.throughput_bps[~served] == 0).all()
        assert (performance.available == served).all()
        assert not served[~carrier.scheduled].any()
        airtime = performance.airtime_fraction.sum(axis=1)
        assert (airtime <= 1 + 1e-9).all()
    kpis = result.kpis
    assert 0 <= kpis.run.available_fraction <= 1
    assert kpis.run.delivered_bits + kpis.run.unmet_bits > 0
    terminals = {(record.carrier_id, record.terminal_id): record for record in kpis.terminals}
    assert terminals[("c1", "ut1")].backup_fraction > 0
    assert terminals[("c2", "ut2")].available_fraction == 1
    assert kpis.validation is not None and kpis.validation.valid
    assert kpis.validation.counts == {"power_budget": 1}
    assert kpis.assets is not None
    power = [r for r in kpis.assets.interfaces if r.node_id == "sat1" and r.port == "user" and r.resource.value == "power"]
    assert power[0].over_capacity_fraction == pytest.approx(0.5)
