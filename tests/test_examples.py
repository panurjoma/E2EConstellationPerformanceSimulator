"""The example studies bundled with the demo frontend stay valid and evaluable (ADR-E2EPS-037)."""

from pathlib import Path

import pytest

from e2eps.plan.models import Plan, TimeBase
from e2eps.scenario.models import Scenario, UserTerminal
from e2eps.validation.validate import validate_plan

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "frontend" / "public" / "examples"
GOLDEN_DIR = Path(__file__).resolve().parent / "pipeline" / "golden"


def _study(name: str) -> tuple[Plan, Scenario, TimeBase]:
    folder = EXAMPLES_DIR / name
    return (
        Plan.model_validate_json((folder / "plan.json").read_text()),
        Scenario.model_validate_json((folder / "scenario.json").read_text()),
        TimeBase.model_validate_json((folder / "time_base.json").read_text()),
    )


@pytest.mark.parametrize("name", ["basic", "constellation", "caribbean"])
def test_example_study_is_valid(name: str) -> None:
    report = validate_plan(*_study(name))

    assert report.valid, [violation.message for violation in report.violations]


@pytest.mark.parametrize("part", ["scenario", "plan", "time_base"])
def test_basic_example_is_the_golden_study(part: str) -> None:
    assert (EXAMPLES_DIR / "basic" / f"{part}.json").read_text() == (GOLDEN_DIR / f"{part}.json").read_text()


def test_constellation_example_has_the_demo_shape() -> None:
    plan, scenario, time_base = _study("constellation")
    satellites = [node for node in scenario.nodes if node.kind == "satellite"]
    isl_paths = [
        route.path.nodes
        for entry in plan.entries
        for beam in entry.beams
        for route in beam.routes
        if sum(node.startswith("sat") for node in route.path.nodes) > 1
    ]

    assert len(satellites) == 24
    assert len({satellite.orbit.raan_deg for satellite in satellites}) == 4
    assert {carrier.id for carrier in scenario.carriers} == {"c1", "c2", "c3", "c4"}
    assert time_base.window_s == 600.0
    assert isl_paths


def test_caribbean_example_serves_the_cruise_ship_from_miami() -> None:
    plan, scenario, _ = _study("caribbean")
    ship = next(node for node in scenario.nodes if node.id == "ut_msc_caribean")
    ship_routes = [
        list(route.path.nodes)
        for entry in plan.entries
        for beam in entry.beams
        for route in beam.routes
        if route.path.nodes[-1] == ship.id
    ]

    assert isinstance(ship, UserTerminal)
    assert ship.subtype == "maritime_mobile"
    assert ship.motion is not None
    assert ship_routes == [["gw_miami", "sat51", "ut_msc_caribean"]]
