from datetime import UTC, datetime

import numpy as np
import pytest

from e2eps.geometry.wgs84 import SEMI_MAJOR_AXIS_M
from e2eps.position.hops import path_geometry
from e2eps.position.provider import NodeStates, keplerian_provider
from e2eps.scenario.models import Scenario

A = SEMI_MAJOR_AXIS_M
GROUND = (np.array([A, 0.0, 0.0]), np.array([1.0, 0.0, 0.0]), True)
OVERHEAD = (np.array([A + 1_000e3, 0.0, 0.0]), np.array([-1.0, 0.0, 0.0]), False)
NEIGHBOUR = (np.array([A + 1_000e3, 500e3, 0.0]), np.array([-1.0, 0.0, 0.0]), False)
BEHIND = (np.array([-A - 1_000e3, 0.0, 0.0]), np.array([1.0, 0.0, 0.0]), False)


def _states(*nodes: tuple[np.ndarray, np.ndarray, bool]) -> NodeStates:
    return NodeStates(
        ecef_m=np.stack([position for position, _, _ in nodes])[None],
        boresight=np.stack([boresight for _, boresight, _ in nodes])[None],
        is_ground=np.array([ground for _, _, ground in nodes]),
    )


def test_uplink_then_isl_geometry() -> None:
    geometry = path_geometry(_states(GROUND, OVERHEAD, NEIGHBOUR))

    assert geometry.distance_m == pytest.approx(np.array([[1_000e3, 500e3]]))
    assert geometry.elevation_rad[0, 0] == pytest.approx(np.pi / 2)
    assert np.isnan(geometry.elevation_rad[0, 1])
    assert geometry.line_of_sight.tolist() == [[True, True]]
    assert geometry.tx_off_axis_rad[0, 0] == pytest.approx(0.0, abs=1e-12)
    assert geometry.rx_off_axis_rad[0, 0] == pytest.approx(0.0, abs=1e-12)


def test_downlink_elevation_is_seen_from_the_ground_receiver() -> None:
    geometry = path_geometry(_states(NEIGHBOUR, GROUND))

    assert geometry.elevation_rad[0, 0] == pytest.approx(np.arctan2(1_000e3, 500e3))
    assert geometry.tx_off_axis_rad[0, 0] == pytest.approx(np.arctan2(500e3, 1_000e3))


def test_hops_below_the_horizon_or_through_the_earth_have_no_line_of_sight() -> None:
    assert path_geometry(_states(GROUND, BEHIND)).line_of_sight.tolist() == [[False]]
    assert path_geometry(_states(OVERHEAD, BEHIND)).line_of_sight.tolist() == [[False]]
    assert path_geometry(_states(OVERHEAD, NEIGHBOUR), grazing_altitude_m=1_100e3).line_of_sight.tolist() == [[False]]


def test_path_geometry_from_the_keplerian_provider(scenario: Scenario) -> None:
    provider = keplerian_provider(scenario, epoch_utc=datetime(2026, 12, 15, tzinfo=UTC))
    states = provider(["ut1", "sat1", "gw1"], offsets_s=np.arange(0.0, 86_400.0, 60.0))

    geometry = path_geometry(states)

    assert geometry.distance_m.shape == (1_440, 2)
    assert geometry.line_of_sight.tolist() == (np.nan_to_num(geometry.elevation_rad) >= 0.0).tolist()
    assert geometry.line_of_sight.any() and not geometry.line_of_sight.all()
    assert (geometry.distance_m >= 1_050e3 - 1e3).all()
