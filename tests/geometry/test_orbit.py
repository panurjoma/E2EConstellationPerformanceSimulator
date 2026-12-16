from datetime import UTC, datetime, timedelta, timezone

import numpy as np
import pytest

from e2eps.geometry.orbit import (
    EARTH_ROTATION_RAD_S,
    circular_orbit_eci,
    earth_rotation_rad,
    eci_to_ecef,
    gmst_rad,
    mean_motion_rad_s,
    orbital_period_s,
)

J2000 = datetime(2000, 1, 1, 12, tzinfo=UTC)
RADIUS = 6_378_137.0 + 1_050e3


def test_gmst_at_j2000_and_one_sidereal_day_later() -> None:
    assert gmst_rad(J2000) == pytest.approx(np.deg2rad(280.46061837))
    assert gmst_rad(J2000.astimezone(timezone(timedelta(hours=2)))) == pytest.approx(gmst_rad(J2000))
    sidereal_day = timedelta(seconds=86_164.0905)
    assert gmst_rad(J2000 + sidereal_day) == pytest.approx(gmst_rad(J2000), abs=1e-4)


def test_mean_motion_gives_the_leo_period() -> None:
    period_s = 2 * np.pi / mean_motion_rad_s(RADIUS)
    assert period_s / 60 == pytest.approx(106.2, abs=0.1)


def test_orbital_period_is_one_turn_of_the_mean_motion() -> None:
    assert float(orbital_period_s(RADIUS)) * float(mean_motion_rad_s(RADIUS)) == pytest.approx(2 * np.pi)


def test_circular_orbit_keeps_radius_and_closes_after_one_period() -> None:
    period = 2 * np.pi / float(mean_motion_rad_s(RADIUS))
    eci = circular_orbit_eci(
        radius_m=RADIUS, inclination_rad=np.deg2rad(53.0), raan_rad=0.3, arg_latitude_rad=1.0, offsets_s=[0.0, 600.0, period]
    )

    assert np.linalg.norm(eci, axis=-1) == pytest.approx(np.full(3, RADIUS))
    assert eci[2] == pytest.approx(eci[0])


def test_circular_orbit_orientation() -> None:
    equatorial = circular_orbit_eci(radius_m=RADIUS, inclination_rad=0.0, raan_rad=0.0, arg_latitude_rad=1.0, offsets_s=[0.0])
    polar_top = circular_orbit_eci(
        radius_m=RADIUS, inclination_rad=np.pi / 2, raan_rad=0.5, arg_latitude_rad=np.pi / 2, offsets_s=[0.0]
    )

    assert equatorial[0, 2] == pytest.approx(0.0)
    assert polar_top[0] == pytest.approx(np.array([0.0, 0.0, RADIUS]), abs=1e-6)


def test_eci_to_ecef_rotates_against_the_earth() -> None:
    ecef = eci_to_ecef(np.array([[1.0, 0.0, 5.0], [1.0, 0.0, 5.0]]), rotation_rad=np.array([0.0, np.pi / 2]))

    assert ecef == pytest.approx(np.array([[1.0, 0.0, 5.0], [0.0, -1.0, 5.0]]), abs=1e-12)


def test_earth_rotation_angle_grows_at_the_sidereal_rate() -> None:
    angle = earth_rotation_rad(epoch_utc=J2000, offsets_s=[0.0, 100.0])

    assert angle[1] - angle[0] == pytest.approx(100.0 * EARTH_ROTATION_RAD_S)
    assert angle[0] == pytest.approx(gmst_rad(J2000))
