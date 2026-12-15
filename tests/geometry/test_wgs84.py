import numpy as np
import pytest

from e2eps.geometry.wgs84 import (
    SEMI_MAJOR_AXIS_M,
    SEMI_MINOR_AXIS_M,
    geodetic_to_ecef,
    local_up,
    meridian_radius_m,
    prime_vertical_radius_m,
)


def test_radii_of_curvature_at_equator_and_pole() -> None:
    assert prime_vertical_radius_m(0.0) == pytest.approx(SEMI_MAJOR_AXIS_M)
    assert meridian_radius_m(0.0) == pytest.approx(SEMI_MINOR_AXIS_M**2 / SEMI_MAJOR_AXIS_M)
    assert prime_vertical_radius_m(np.pi / 2) == pytest.approx(meridian_radius_m(np.pi / 2))


def test_geodetic_to_ecef_on_axes_and_on_the_ellipsoid() -> None:
    equator = geodetic_to_ecef(lat_rad=0.0, lon_rad=np.pi / 2, alt_m=1000.0)
    pole = geodetic_to_ecef(lat_rad=np.pi / 2, lon_rad=0.0, alt_m=0.0)
    madrid = geodetic_to_ecef(lat_rad=np.deg2rad(40.4), lon_rad=np.deg2rad(-3.7), alt_m=0.0)

    assert equator == pytest.approx(np.array([0.0, SEMI_MAJOR_AXIS_M + 1000.0, 0.0]), abs=1e-6)
    assert pole == pytest.approx(np.array([0.0, 0.0, SEMI_MINOR_AXIS_M]), abs=1e-6)
    radial = (madrid[0] ** 2 + madrid[1] ** 2) / SEMI_MAJOR_AXIS_M**2 + madrid[2] ** 2 / SEMI_MINOR_AXIS_M**2
    assert radial == pytest.approx(1.0)


def test_local_up_is_the_ellipsoid_normal() -> None:
    lat, lon = np.deg2rad(45.0), np.deg2rad(10.0)
    up = local_up(lat_rad=lat, lon_rad=lon)
    surface = geodetic_to_ecef(lat_rad=lat, lon_rad=lon, alt_m=0.0)
    raised = geodetic_to_ecef(lat_rad=lat, lon_rad=lon, alt_m=1000.0)

    assert np.linalg.norm(up) == pytest.approx(1.0)
    assert (raised - surface) / 1000.0 == pytest.approx(up)
    assert np.dot(up, surface / np.linalg.norm(surface)) < 1.0
