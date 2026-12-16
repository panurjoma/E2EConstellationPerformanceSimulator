from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pytest
from numpy.typing import ArrayLike

from e2eps.api.plan_view import entry_view, geodetic_tracks_deg, node_subtype, node_tracks, plan_view
from e2eps.geometry.wgs84 import SEMI_MAJOR_AXIS_M, geodetic_to_ecef
from e2eps.plan.adaptor import schedule_plan
from e2eps.plan.models import Plan, TimeBase
from e2eps.position.provider import NodeStates
from e2eps.scenario.models import Satellite, Scenario, UserTerminal

GOLDEN = Path(__file__).parents[1] / "pipeline" / "golden"


@pytest.fixture(scope="module")
def scenario() -> Scenario:
    return Scenario.model_validate_json((GOLDEN / "scenario.json").read_text())


@pytest.fixture(scope="module")
def plan() -> Plan:
    return Plan.model_validate_json((GOLDEN / "plan.json").read_text())


@pytest.fixture(scope="module")
def time_base() -> TimeBase:
    return TimeBase.model_validate_json((GOLDEN / "time_base.json").read_text())


def test_geodetic_tracks_deg_converts_to_degrees_and_metres() -> None:
    ecef = geodetic_to_ecef(lat_rad=np.deg2rad(40.4), lon_rad=np.deg2rad(-3.7), alt_m=550e3)

    lat, lon, alt = geodetic_tracks_deg(ecef)

    assert (float(lat), float(lon), float(alt)) == pytest.approx((40.4, -3.7, 550e3), abs=1e-6)


def test_node_subtype_of_ground_nodes_and_satellites(scenario: Scenario) -> None:
    subtypes = {node.id: node_subtype(node) for node in scenario.nodes}

    assert subtypes["ut1"] == "fixed_dish"
    satellite = scenario.node("sat1")
    assert isinstance(satellite, Satellite)
    assert subtypes["sat1"] == satellite.payload.value


def test_node_tracks_follow_the_provider(scenario: Scenario) -> None:
    def provider(node_ids: Sequence[str], *, offsets_s: ArrayLike) -> NodeStates:
        steps = np.asarray(offsets_s).size
        ecef = np.zeros((steps, len(node_ids), 3))
        ecef[..., 0] = SEMI_MAJOR_AXIS_M + 1_000.0
        ecef[1, 0] = np.nan
        return NodeStates(ecef_m=ecef, boresight=ecef, is_ground=np.zeros(len(node_ids), dtype=bool))

    tracks = node_tracks(scenario.nodes[:2], provider=provider, offsets_s=np.array([0.0, 10.0]))

    assert [track.node_id for track in tracks] == [node.id for node in scenario.nodes[:2]]
    assert tracks[0].lat_deg == [0.0, None]
    assert tracks[1].lon_deg == [0.0, 0.0]
    assert tracks[1].alt_m == pytest.approx([1_000.0, 1_000.0])


def test_entry_view_lists_paths_in_scheduled_order(plan: Plan, time_base: TimeBase) -> None:
    schedule = schedule_plan(plan, time_base=time_base)[0]

    view = entry_view(schedule)

    assert (view.entry_index, view.carrier_id) == (schedule.entry_index, schedule.carrier_id)
    assert view.steps == schedule.steps.tolist()
    terminal = view.terminals[0]
    assert [path.nodes for path in terminal.paths] == [list(path.nodes) for path in schedule.terminals[0].paths]
    assert [path.rank for path in terminal.paths] == sorted(path.rank for path in terminal.paths)


def test_plan_view_of_the_golden_study(plan: Plan, scenario: Scenario, time_base: TimeBase) -> None:
    view = plan_view(plan, scenario, time_base)
    tracks = {track.node_id: track for track in view.nodes}

    assert len(view.offsets_s) == 30
    terminal = scenario.node("ut1")
    assert isinstance(terminal, UserTerminal)
    assert tracks["ut1"].lat_deg[0] == pytest.approx(terminal.position.lat_deg)
    assert all(altitude is not None and altitude > 500e3 for altitude in tracks["sat1"].alt_m)
    assert len(view.entries) == len(plan.entries)
