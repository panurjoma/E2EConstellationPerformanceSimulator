from datetime import UTC, datetime
from typing import Any

import numpy as np
import pytest

from e2eps.geometry.visibility import distance_m, nadir
from e2eps.geometry.wgs84 import SEMI_MAJOR_AXIS_M, geodetic_to_ecef, local_up
from e2eps.position.provider import keplerian_provider
from e2eps.scenario.models import Scenario

EPOCH = datetime(2026, 12, 15, tzinfo=UTC)


def test_provider_rejects_unknown_nodes(scenario: Scenario) -> None:
    with pytest.raises(KeyError, match="unknown node x, y"):
        keplerian_provider(scenario, epoch_utc=EPOCH)(["ut1", "x", "y"], offsets_s=[0.0])


def test_fixed_ground_node_stays_at_its_geodetic_position(scenario: Scenario) -> None:
    states = keplerian_provider(scenario, epoch_utc=EPOCH)(["gw1", "sat1"], offsets_s=[0.0, 60.0, 120.0])
    lat, lon = np.deg2rad(40.4), np.deg2rad(-3.7)

    assert states.ecef_m.shape == (3, 2, 3)
    assert states.is_ground.tolist() == [True, False]
    assert states.ecef_m[:, 0] == pytest.approx(np.tile(geodetic_to_ecef(lat_rad=lat, lon_rad=lon, alt_m=0.0), (3, 1)))
    assert states.boresight[:, 0] == pytest.approx(np.tile(local_up(lat_rad=lat, lon_rad=lon), (3, 1)))


def test_maritime_terminal_moves_at_its_speed(scenario: Scenario) -> None:
    states = keplerian_provider(scenario, epoch_utc=EPOCH)(["ut2"], offsets_s=[0.0, 100.0])

    assert distance_m(states.ecef_m[0, 0], states.ecef_m[1, 0]) == pytest.approx(1_000.0, rel=1e-3)


def test_satellite_keeps_its_altitude_and_looks_at_nadir(scenario: Scenario) -> None:
    states = keplerian_provider(scenario, epoch_utc=EPOCH)(["sat1"], offsets_s=7.0)
    position = states.ecef_m[:, 0]

    assert np.linalg.norm(position, axis=-1) == pytest.approx([SEMI_MAJOR_AXIS_M + 1_050e3])
    assert states.boresight[:, 0] == pytest.approx(nadir(position))


def test_satellite_track_accounts_for_earth_rotation(raw_scenario: dict[str, Any]) -> None:
    equatorial = raw_scenario["nodes"][4] | {
        "orbit": {"altitude_m": 35_786e3, "inclination_deg": 0.0, "raan_deg": 0.0, "arg_latitude_deg": 0.0}
    }
    scenario = Scenario.model_validate(raw_scenario | {"nodes": [equatorial]})
    states = keplerian_provider(scenario, epoch_utc=EPOCH)(["sat1"], offsets_s=[0.0, 3_600.0])

    drift = np.arccos(np.dot(*states.ecef_m[:, 0]) / np.prod(np.linalg.norm(states.ecef_m[:, 0], axis=-1)))
    assert np.rad2deg(drift) < 0.2
