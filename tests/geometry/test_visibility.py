import numpy as np
import pytest

from e2eps.geometry.visibility import (
    _angle_rad,
    _unit,
    clears_ellipsoid,
    distance_m,
    elevation_rad,
    nadir,
    off_axis_rad,
)
from e2eps.geometry.wgs84 import SEMI_MAJOR_AXIS_M

A = SEMI_MAJOR_AXIS_M
GROUND = np.array([A, 0.0, 0.0])
UP = np.array([1.0, 0.0, 0.0])
OVERHEAD = np.array([A + 1_000e3, 0.0, 0.0])


def test_unit_and_angle() -> None:
    assert _unit(np.array([3.0, 4.0, 0.0])) == pytest.approx([0.6, 0.8, 0.0])
    assert _angle_rad(np.array([1.0, 0.0, 0.0]), np.array([0.0, 2.0, 0.0])) == pytest.approx(np.pi / 2)
    assert _angle_rad(np.array([1.0, 0.0, 0.0]), np.array([1.0, 0.0, 0.0])) == pytest.approx(0.0)


def test_distance() -> None:
    assert distance_m(GROUND, OVERHEAD) == pytest.approx(1_000e3)


def test_elevation_overhead_horizon_and_below() -> None:
    assert elevation_rad(GROUND, OVERHEAD, up=UP) == pytest.approx(np.pi / 2)
    assert elevation_rad(GROUND, GROUND + np.array([0.0, 1e6, 0.0]), up=UP) == pytest.approx(0.0)
    assert elevation_rad(GROUND, GROUND + np.array([-1.0, 1.0, 0.0]), up=UP) == pytest.approx(-np.pi / 4)


def test_nadir_and_off_axis() -> None:
    assert nadir(OVERHEAD) == pytest.approx([-1.0, 0.0, 0.0])
    assert off_axis_rad(OVERHEAD, GROUND, boresight=nadir(OVERHEAD)) == pytest.approx(0.0, abs=1e-12)
    slanted = GROUND + np.array([0.0, 1_000e3, 0.0])
    assert off_axis_rad(OVERHEAD, slanted, boresight=nadir(OVERHEAD)) == pytest.approx(np.arctan2(1e6, 1e6))


def test_clears_ellipsoid_blocks_paths_through_the_earth() -> None:
    sat_x = np.array([A + 1_000e3, 0.0, 0.0])
    sat_minus_x = -sat_x
    sat_y = np.array([0.0, A + 1_000e3, 0.0])
    sat_near = np.array([A + 1_000e3, 500e3, 0.0])

    assert clears_ellipsoid(np.stack([sat_x, sat_x, sat_x]), np.stack([sat_minus_x, sat_near, sat_x])).tolist() == [
        False,
        True,
        True,
    ]
    assert not clears_ellipsoid(sat_x, sat_y)
    assert clears_ellipsoid(sat_x, sat_near, grazing_altitude_m=900e3)
    assert not clears_ellipsoid(sat_x, sat_near, grazing_altitude_m=1_100e3)


def test_clears_ellipsoid_uses_the_polar_flattening() -> None:
    above_pole = np.array([[-300e3, 0.0, 6_365e3], [300e3, 0.0, 6_365e3]])

    assert clears_ellipsoid(above_pole[0], above_pole[1])
    assert not clears_ellipsoid(above_pole[0] * np.array([1, 1, 0.995]), above_pole[1] * np.array([1, 1, 0.995]))
