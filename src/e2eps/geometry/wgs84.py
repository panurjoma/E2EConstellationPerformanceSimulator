"""WGS-84 ellipsoid: geodetic to and from Earth-fixed (ECEF) coordinates, local vertical and radii of curvature.

Angles are in radians and lengths in metres; arrays broadcast.
"""

import numpy as np
from numpy.typing import ArrayLike

from e2eps_perf.units import FloatArray

SEMI_MAJOR_AXIS_M = 6_378_137.0
FLATTENING = 1.0 / 298.257223563
SEMI_MINOR_AXIS_M = SEMI_MAJOR_AXIS_M * (1.0 - FLATTENING)
ECCENTRICITY_SQUARED = FLATTENING * (2.0 - FLATTENING)
_GEODETIC_REFINEMENTS = 3


def prime_vertical_radius_m(lat_rad: ArrayLike) -> FloatArray:
    """Radius of curvature N in the prime vertical."""
    sin_lat = np.sin(np.asarray(lat_rad, dtype=np.float64))
    return SEMI_MAJOR_AXIS_M / np.sqrt(1.0 - ECCENTRICITY_SQUARED * sin_lat**2)


def meridian_radius_m(lat_rad: ArrayLike) -> FloatArray:
    """Radius of curvature M in the meridian."""
    sin_lat = np.sin(np.asarray(lat_rad, dtype=np.float64))
    return SEMI_MAJOR_AXIS_M * (1.0 - ECCENTRICITY_SQUARED) / (1.0 - ECCENTRICITY_SQUARED * sin_lat**2) ** 1.5


def geodetic_to_ecef(*, lat_rad: ArrayLike, lon_rad: ArrayLike, alt_m: ArrayLike) -> FloatArray:
    """ECEF position, shape (..., 3)."""
    lat, lon, alt = (np.asarray(value, dtype=np.float64) for value in (lat_rad, lon_rad, alt_m))
    n = prime_vertical_radius_m(lat)
    return np.stack(
        [
            (n + alt) * np.cos(lat) * np.cos(lon),
            (n + alt) * np.cos(lat) * np.sin(lon),
            (n * (1.0 - ECCENTRICITY_SQUARED) + alt) * np.sin(lat),
        ],
        axis=-1,
    )


def ecef_to_geodetic(ecef_m: ArrayLike) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Geodetic latitude, longitude (rad) and ellipsoidal height (m) of ECEF positions of shape (..., 3).

    Bowring's closed form as the first guess, refined by ``tan(lat) = (z + e^2 N sin(lat)) / p``; the height formula
    holds at the poles.
    """
    position = np.asarray(ecef_m, dtype=np.float64)
    x, y, z = position[..., 0], position[..., 1], position[..., 2]
    p = np.hypot(x, y)
    theta = np.arctan2(z * SEMI_MAJOR_AXIS_M, p * SEMI_MINOR_AXIS_M)
    second_eccentricity_squared = ECCENTRICITY_SQUARED / (1.0 - ECCENTRICITY_SQUARED)
    lat = np.arctan2(
        z + second_eccentricity_squared * SEMI_MINOR_AXIS_M * np.sin(theta) ** 3,
        p - ECCENTRICITY_SQUARED * SEMI_MAJOR_AXIS_M * np.cos(theta) ** 3,
    )
    for _ in range(_GEODETIC_REFINEMENTS):
        lat = np.arctan2(z + ECCENTRICITY_SQUARED * prime_vertical_radius_m(lat) * np.sin(lat), p)
    sin_lat = np.sin(lat)
    alt = p * np.cos(lat) + z * sin_lat - SEMI_MAJOR_AXIS_M * np.sqrt(1.0 - ECCENTRICITY_SQUARED * sin_lat**2)
    return lat, np.arctan2(y, x), alt


def local_up(*, lat_rad: ArrayLike, lon_rad: ArrayLike) -> FloatArray:
    """Unit ellipsoid normal (geodetic zenith) in ECEF, shape (..., 3)."""
    lat, lon = np.asarray(lat_rad, dtype=np.float64), np.asarray(lon_rad, dtype=np.float64)
    return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], axis=-1)
