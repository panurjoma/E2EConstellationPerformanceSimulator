"""Hop geometry between ECEF positions: distance, elevation, off-axis angle and line of sight. Arrays are (..., 3)."""

import numpy as np
from numpy.typing import ArrayLike

from e2eps.geometry.wgs84 import SEMI_MAJOR_AXIS_M, SEMI_MINOR_AXIS_M
from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray


def _unit(vectors: FloatArray) -> FloatArray:
    return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)


def _angle_rad(first: FloatArray, second: FloatArray) -> FloatArray:
    cosine = np.sum(_unit(first) * _unit(second), axis=-1)
    return np.arccos(np.clip(cosine, -1.0, 1.0))


def distance_m(source: ArrayLike, target: ArrayLike) -> FloatArray:
    return np.linalg.norm(np.asarray(target, dtype=np.float64) - np.asarray(source, dtype=np.float64), axis=-1)


def elevation_rad(ground: ArrayLike, target: ArrayLike, *, up: ArrayLike) -> FloatArray:
    """Elevation of ``target`` above the local horizon of ``ground``, whose unit zenith is ``up``."""
    line = np.asarray(target, dtype=np.float64) - np.asarray(ground, dtype=np.float64)
    return np.pi / 2.0 - _angle_rad(line, np.asarray(up, dtype=np.float64))


def off_axis_rad(source: ArrayLike, target: ArrayLike, *, boresight: ArrayLike) -> FloatArray:
    """Angle at ``source`` between its boresight and the direction to ``target`` (the scan angle of a phased array)."""
    line = np.asarray(target, dtype=np.float64) - np.asarray(source, dtype=np.float64)
    return _angle_rad(line, np.asarray(boresight, dtype=np.float64))


def nadir(position: ArrayLike) -> FloatArray:
    """Unit vector from a position towards the Earth's centre."""
    return -_unit(np.asarray(position, dtype=np.float64))


def clears_ellipsoid(source: ArrayLike, target: ArrayLike, *, grazing_altitude_m: float = 0.0) -> BoolArray:
    """True where the segment between two points stays above the ellipsoid raised by ``grazing_altitude_m``.

    The ellipsoid is scaled to a unit sphere, and the closest point of the segment to the centre is checked.
    """
    scale = np.array([1.0, 1.0, (SEMI_MAJOR_AXIS_M + grazing_altitude_m) / (SEMI_MINOR_AXIS_M + grazing_altitude_m)])
    scale = scale / (SEMI_MAJOR_AXIS_M + grazing_altitude_m)
    start = np.asarray(source, dtype=np.float64) * scale
    direction = np.asarray(target, dtype=np.float64) * scale - start
    length_squared = np.sum(direction * direction, axis=-1)
    safe_length = np.where(length_squared > 0.0, length_squared, 1.0)
    fraction = np.clip(-np.sum(start * direction, axis=-1) / safe_length, 0.0, 1.0)
    closest = start + fraction[..., None] * direction
    return np.sum(closest * closest, axis=-1) > 1.0
