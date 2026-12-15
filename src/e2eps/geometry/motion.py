"""Dead reckoning of a moving ground node at constant speed and heading on the WGS-84 ellipsoid.

The track is a rhumb line. Latitude advances with the meridian radius at the start; longitude uses the prime
vertical radius at the mid latitude. This is accurate for ship speeds over windows of hours.
"""

import numpy as np
from numpy.typing import ArrayLike

from e2eps.geometry.wgs84 import meridian_radius_m, prime_vertical_radius_m
from e2eps_perf.units import FloatArray

_MAX_LAT_RAD = np.deg2rad(89.9)


def _wrap_longitude(lon_rad: FloatArray) -> FloatArray:
    return (lon_rad + np.pi) % (2.0 * np.pi) - np.pi


def dead_reckon(
    *, lat_rad: float, lon_rad: float, alt_m: float, speed_mps: float, heading_rad: float, offsets_s: ArrayLike
) -> tuple[FloatArray, FloatArray]:
    """Latitude and longitude at each offset; heading is clockwise from north. Latitude is clipped at 89.9 degrees."""
    distance = speed_mps * np.asarray(offsets_s, dtype=np.float64)
    lat = np.clip(lat_rad + distance * np.cos(heading_rad) / (meridian_radius_m(lat_rad) + alt_m), -_MAX_LAT_RAD, _MAX_LAT_RAD)
    mid = 0.5 * (lat_rad + lat)
    lon = lon_rad + distance * np.sin(heading_rad) / ((prime_vertical_radius_m(mid) + alt_m) * np.cos(mid))
    return lat, _wrap_longitude(lon)
