import numpy as np
import pytest

from e2eps.geometry.motion import _wrap_longitude, dead_reckon
from e2eps.geometry.wgs84 import meridian_radius_m, prime_vertical_radius_m


def test_wrap_longitude_into_minus_pi_to_pi() -> None:
    assert _wrap_longitude(np.array([np.pi + 0.1, -np.pi - 0.1, 0.2])) == pytest.approx([-np.pi + 0.1, np.pi - 0.1, 0.2])


def test_zero_speed_stays_put() -> None:
    lat, lon = dead_reckon(lat_rad=0.5, lon_rad=-0.2, alt_m=0.0, speed_mps=0.0, heading_rad=1.0, offsets_s=[0.0, 3600.0])

    assert lat.tolist() == [0.5, 0.5]
    assert lon == pytest.approx([-0.2, -0.2])


def test_north_and_east_headings_follow_the_radii_of_curvature() -> None:
    north_lat, north_lon = dead_reckon(lat_rad=0.0, lon_rad=0.0, alt_m=0.0, speed_mps=10.0, heading_rad=0.0, offsets_s=[1000.0])
    east_lat, east_lon = dead_reckon(
        lat_rad=0.0, lon_rad=0.0, alt_m=0.0, speed_mps=10.0, heading_rad=np.pi / 2, offsets_s=[1000.0]
    )

    assert north_lat == pytest.approx([10_000.0 / meridian_radius_m(0.0)])
    assert north_lon == pytest.approx([0.0])
    assert east_lat == pytest.approx([0.0], abs=1e-15)
    assert east_lon == pytest.approx([10_000.0 / prime_vertical_radius_m(0.0)])


def test_latitude_is_clipped_near_the_pole() -> None:
    lat, _ = dead_reckon(lat_rad=np.deg2rad(89.0), lon_rad=0.0, alt_m=0.0, speed_mps=100.0, heading_rad=0.0, offsets_s=[86_400.0])

    assert lat == pytest.approx([np.deg2rad(89.9)])
