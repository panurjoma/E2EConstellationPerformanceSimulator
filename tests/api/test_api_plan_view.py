from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pytest
from numpy.typing import ArrayLike

from e2eps.api.plan_view import (
    ORBIT_SAMPLES,
    _port,
    entry_view,
    geodetic_tracks_deg,
    hop_view,
    interface_view,
    node_subtype,
    node_tracks,
    orbit_ring,
    orbit_ring_ecef,
    path_view,
    plan_view,
)
from e2eps.geometry.orbit import gmst_rad
from e2eps.geometry.wgs84 import SEMI_MAJOR_AXIS_M, geodetic_to_ecef
from e2eps.plan.adaptor import schedule_plan
from e2eps.plan.models import Plan, TimeBase
from e2eps.position.provider import NodeStates, keplerian_provider
from e2eps.scenario.models import Gateway, Satellite, Scenario, UserTerminal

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


def test_orbit_ring_ecef_is_a_closed_circle_of_the_orbit_radius() -> None:
    radius = SEMI_MAJOR_AXIS_M + 1_050e3

    ring = orbit_ring_ecef(radius_m=radius, inclination_rad=np.deg2rad(89.0), raan_rad=0.3, rotation_rad=0.0, samples=12)

    assert ring.shape == (13, 3)
    np.testing.assert_allclose(np.linalg.norm(ring, axis=-1), radius)
    np.testing.assert_allclose(ring[0], ring[-1], atol=1e-3)
    assert np.max(np.abs(ring[:, 2])) == pytest.approx(radius * np.sin(np.deg2rad(89.0)), rel=1e-3)


def test_orbit_ring_ecef_rotates_with_the_earth_angle() -> None:
    radius = SEMI_MAJOR_AXIS_M + 1_050e3
    still = orbit_ring_ecef(radius_m=radius, inclination_rad=0.5, raan_rad=0.0, rotation_rad=0.0, samples=4)

    turned = orbit_ring_ecef(radius_m=radius, inclination_rad=0.5, raan_rad=np.pi / 2, rotation_rad=np.pi / 2, samples=4)

    np.testing.assert_allclose(turned, still, atol=1e-6)


def test_orbit_ring_of_a_satellite_passes_through_it_at_the_epoch(scenario: Scenario, time_base: TimeBase) -> None:
    satellite = scenario.node("sat1")
    assert isinstance(satellite, Satellite)
    provider = keplerian_provider(scenario, epoch_utc=time_base.epoch_utc)
    rotation = gmst_rad(time_base.epoch_utc)

    ring = orbit_ring(satellite.orbit, rotation_rad=rotation)
    track = node_tracks([satellite], provider=provider, offsets_s=np.array([0.0]), rotation_rad=rotation)[0]

    assert len(ring.lat_deg) == ORBIT_SAMPLES + 1
    # A spherical orbit sits up to about 21 km higher above the flattened ellipsoid near the poles.
    assert ring.alt_m == pytest.approx([satellite.orbit.altitude_m] * (ORBIT_SAMPLES + 1), abs=22e3)
    assert track.orbit == ring
    lat, lon, alt = track.lat_deg[0], track.lon_deg[0], track.alt_m[0]
    assert lat is not None and lon is not None and alt is not None
    position = geodetic_to_ecef(lat_rad=np.deg2rad(lat), lon_rad=np.deg2rad(lon), alt_m=alt)
    samples = geodetic_to_ecef(
        lat_rad=np.deg2rad(np.array(ring.lat_deg, dtype=float)),
        lon_rad=np.deg2rad(np.array(ring.lon_deg, dtype=float)),
        alt_m=np.array(ring.alt_m, dtype=float),
    )
    spacing_m = 2 * np.pi * (SEMI_MAJOR_AXIS_M + satellite.orbit.altitude_m) / ORBIT_SAMPLES
    assert np.min(np.linalg.norm(samples - position, axis=-1)) < spacing_m


def test_node_tracks_give_no_orbit_without_rotation_or_for_ground_nodes(scenario: Scenario, time_base: TimeBase) -> None:
    provider = keplerian_provider(scenario, epoch_utc=time_base.epoch_utc)
    nodes = [scenario.node("ut1"), scenario.node("sat1")]

    plain = node_tracks(nodes, provider=provider, offsets_s=np.array([0.0]))
    rotated = node_tracks(nodes, provider=provider, offsets_s=np.array([0.0]), rotation_rad=0.0)

    assert [track.orbit for track in plain] == [None, None]
    assert rotated[0].orbit is None
    assert rotated[1].orbit is not None


def test_port_names_the_node_field_holding_the_interface(scenario: Scenario) -> None:
    satellite = scenario.node("sat1")
    assert isinstance(satellite, Satellite)
    assert satellite.user_antenna is not None

    assert _port(satellite, satellite.user_antenna) == "user_antenna"


def test_interface_view_of_rf_and_optical_interfaces(scenario: Scenario) -> None:
    gateway, station = scenario.node("gw1"), scenario.node("ogs1")
    assert isinstance(gateway, Gateway) and isinstance(station, Gateway)
    assert gateway.rf_antenna is not None and station.optical_terminal is not None

    rf = interface_view(gateway, gateway.rf_antenna)
    optical = interface_view(station, station.optical_terminal)

    assert (rf.port, rf.technology, rf.antenna_type, rf.band, rf.wavelength_nm) == ("rf_antenna", "rf", "dish", "Ka", None)
    assert (optical.port, optical.technology, optical.wavelength_nm, optical.data_rate_bps, optical.band) == (
        "optical_terminal",
        "optical",
        1550.0,
        10e9,
        None,
    )


def test_hop_view_resolves_the_link(scenario: Scenario) -> None:
    hop = hop_view("ogs1", "sat1", scenario=scenario)

    assert (hop.tx, hop.rx, hop.link_class, hop.technology, hop.error) == (
        "ogs1",
        "sat1",
        "optical_feeder_uplink",
        "optical",
        None,
    )
    assert hop.tx_interface is not None and hop.tx_interface.port == "optical_terminal"
    assert hop.rx_interface is not None and hop.rx_interface.port == "optical_terminal"


@pytest.mark.parametrize(("tx", "rx", "message"), [("gw1", "ut1", "between ground nodes"), ("gw1", "nope", "unknown node nope")])
def test_hop_view_reports_unresolved_hops(scenario: Scenario, tx: str, rx: str, message: str) -> None:
    hop = hop_view(tx, rx, scenario=scenario)

    assert hop.link_class is None and hop.tx_interface is None
    assert hop.error is not None and message in hop.error
    assert not hop.error.startswith("'")


def test_path_view_has_one_hop_per_node_pair_only_with_a_scenario(scenario: Scenario) -> None:
    nodes = ["gw1", "sat1", "ut1"]

    assert path_view(beam_id="b1", nodes=nodes).hops == []
    hops = path_view(beam_id="b1", nodes=nodes, scenario=scenario).hops
    assert [(hop.tx, hop.rx, hop.link_class) for hop in hops] == [
        ("gw1", "sat1", "feeder_uplink"),
        ("sat1", "ut1", "user_downlink"),
    ]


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


def test_entry_view_gives_each_terminal_its_scheduled_path(plan: Plan, time_base: TimeBase) -> None:
    schedule = schedule_plan(plan, time_base=time_base)[0]

    view = entry_view(schedule)

    assert (view.entry_index, view.carrier_id) == (schedule.entry_index, schedule.carrier_id)
    assert view.steps == schedule.steps.tolist()
    assert [terminal.terminal_id for terminal in view.terminals] == [terminal.terminal_id for terminal in schedule.terminals]
    assert [(terminal.path.beam_id, terminal.path.nodes) for terminal in view.terminals] == [
        (terminal.path.beam_id, list(terminal.path.nodes)) for terminal in schedule.terminals
    ]


def test_plan_view_of_the_golden_study(plan: Plan, scenario: Scenario, time_base: TimeBase) -> None:
    view = plan_view(plan, scenario, time_base)
    tracks = {track.node_id: track for track in view.nodes}

    assert len(view.offsets_s) == 30
    terminal = scenario.node("ut1")
    assert isinstance(terminal, UserTerminal)
    assert tracks["ut1"].lat_deg[0] == pytest.approx(terminal.position.lat_deg)
    assert all(altitude is not None and altitude > 500e3 for altitude in tracks["sat1"].alt_m)
    assert len(view.entries) == len(plan.entries)
    assert tracks["sat1"].orbit is not None and tracks["ut1"].orbit is None
    first_path = view.entries[0].terminals[0].path
    assert len(first_path.hops) == len(first_path.nodes) - 1
