"""Unperturbed circular orbits (no J2, drag or third bodies) and the inertial to Earth-fixed rotation.

The inertial frame is equatorial with x towards the vernal equinox; Earth-fixed is ECEF. The rotation angle at time
``t`` after the epoch is the Greenwich mean sidereal angle of the epoch plus the Earth rotation rate times ``t``.
"""

from datetime import UTC, datetime

import numpy as np
from numpy.typing import ArrayLike

from e2eps_perf.units import FloatArray

EARTH_GM_M3_S2 = 3.986004418e14
EARTH_ROTATION_RAD_S = 7.2921150e-5
_J2000_JULIAN_DATE = 2_451_545.0
_UNIX_EPOCH_JULIAN_DATE = 2_440_587.5


def gmst_rad(epoch_utc: datetime) -> float:
    """Greenwich mean sidereal angle at ``epoch_utc`` (linear IAU 1982 approximation, UT1 taken as UTC)."""
    julian_date = _UNIX_EPOCH_JULIAN_DATE + epoch_utc.astimezone(UTC).timestamp() / 86_400.0
    degrees = 280.46061837 + 360.98564736629 * (julian_date - _J2000_JULIAN_DATE)
    return float(np.deg2rad(degrees % 360.0))


def mean_motion_rad_s(radius_m: ArrayLike) -> FloatArray:
    return np.sqrt(EARTH_GM_M3_S2 / np.asarray(radius_m, dtype=np.float64) ** 3)


def orbital_period_s(radius_m: ArrayLike) -> FloatArray:
    return 2.0 * np.pi / mean_motion_rad_s(radius_m)


def circular_orbit_eci(
    *, radius_m: float, inclination_rad: float, raan_rad: float, arg_latitude_rad: float, offsets_s: ArrayLike
) -> FloatArray:
    """Inertial position at each offset from the epoch, shape (steps, 3)."""
    u = arg_latitude_rad + mean_motion_rad_s(radius_m) * np.asarray(offsets_s, dtype=np.float64)
    cos_raan, sin_raan, cos_inc = np.cos(raan_rad), np.sin(raan_rad), np.cos(inclination_rad)
    return radius_m * np.stack(
        [
            cos_raan * np.cos(u) - sin_raan * np.sin(u) * cos_inc,
            sin_raan * np.cos(u) + cos_raan * np.sin(u) * cos_inc,
            np.sin(u) * np.sin(inclination_rad),
        ],
        axis=-1,
    )


def eci_to_ecef(positions: ArrayLike, *, rotation_rad: ArrayLike) -> FloatArray:
    """Rotate inertial positions (..., 3) about z by ``-rotation_rad`` (one angle per leading index)."""
    xyz = np.asarray(positions, dtype=np.float64)
    angle = np.asarray(rotation_rad, dtype=np.float64)
    cos_a, sin_a = np.cos(angle), np.sin(angle)
    return np.stack([cos_a * xyz[..., 0] + sin_a * xyz[..., 1], -sin_a * xyz[..., 0] + cos_a * xyz[..., 1], xyz[..., 2]], axis=-1)


def earth_rotation_rad(*, epoch_utc: datetime, offsets_s: ArrayLike) -> FloatArray:
    """Inertial to Earth-fixed rotation angle at each offset from the epoch."""
    return gmst_rad(epoch_utc) + EARTH_ROTATION_RAD_S * np.asarray(offsets_s, dtype=np.float64)
