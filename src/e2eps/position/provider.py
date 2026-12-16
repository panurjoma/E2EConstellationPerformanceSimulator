"""Position provider interface and the in-process Keplerian provider built from the scenario (ADR-E2EPS-026).

The Orbit Model can replace ``keplerian_provider`` with any callable that follows ``PositionProvider``.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

import numpy as np
from numpy.typing import ArrayLike

from e2eps.geometry.motion import dead_reckon
from e2eps.geometry.orbit import circular_orbit_eci, earth_rotation_rad, eci_to_ecef
from e2eps.geometry.visibility import nadir
from e2eps.geometry.wgs84 import SEMI_MAJOR_AXIS_M, geodetic_to_ecef, local_up
from e2eps.scenario.models import Gateway, Satellite, Scenario, UserTerminal
from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray


@dataclass(frozen=True, eq=False)
class NodeStates:
    """ECEF position and unit boresight of each node at each step, shape (steps, nodes, 3).

    The boresight is the geodetic zenith for ground nodes and nadir for satellites. ``is_ground`` has shape (nodes,).
    """

    ecef_m: FloatArray
    boresight: FloatArray
    is_ground: BoolArray


class PositionProvider(Protocol):
    def __call__(self, node_ids: Sequence[str], *, offsets_s: ArrayLike) -> NodeStates: ...


_Track = Callable[[FloatArray], tuple[FloatArray, FloatArray]]


def _ground_track(node: UserTerminal | Gateway) -> _Track:
    lat, lon = np.deg2rad(node.position.lat_deg), np.deg2rad(node.position.lon_deg)
    alt = node.position.alt_m
    motion = node.motion if isinstance(node, UserTerminal) else None

    def track(offsets_s: FloatArray) -> tuple[FloatArray, FloatArray]:
        if motion is None:
            lats, lons = np.full(offsets_s.shape, lat), np.full(offsets_s.shape, lon)
        else:
            lats, lons = dead_reckon(
                lat_rad=lat,
                lon_rad=lon,
                alt_m=alt,
                speed_mps=motion.speed_mps,
                heading_rad=np.deg2rad(motion.heading_deg),
                offsets_s=offsets_s,
            )
        return geodetic_to_ecef(lat_rad=lats, lon_rad=lons, alt_m=alt), local_up(lat_rad=lats, lon_rad=lons)

    return track


def _satellite_track(node: Satellite, *, epoch_utc: datetime) -> _Track:
    """The orbit radius is the WGS-84 equatorial radius plus the altitude."""
    orbit = node.orbit

    def track(offsets_s: FloatArray) -> tuple[FloatArray, FloatArray]:
        eci = circular_orbit_eci(
            radius_m=SEMI_MAJOR_AXIS_M + orbit.altitude_m,
            inclination_rad=np.deg2rad(orbit.inclination_deg),
            raan_rad=np.deg2rad(orbit.raan_deg),
            arg_latitude_rad=np.deg2rad(orbit.arg_latitude_deg),
            offsets_s=offsets_s,
        )
        ecef = eci_to_ecef(eci, rotation_rad=earth_rotation_rad(epoch_utc=epoch_utc, offsets_s=offsets_s))
        return ecef, nadir(ecef)

    return track


def keplerian_provider(scenario: Scenario, *, epoch_utc: datetime) -> PositionProvider:
    """Circular unperturbed orbits, fixed ground nodes and dead-reckoned maritime terminals on WGS-84."""
    tracks: dict[str, _Track] = {
        node.id: _satellite_track(node, epoch_utc=epoch_utc) if isinstance(node, Satellite) else _ground_track(node)
        for node in scenario.nodes
    }
    ground = {node.id: not isinstance(node, Satellite) for node in scenario.nodes}

    def provide(node_ids: Sequence[str], *, offsets_s: ArrayLike) -> NodeStates:
        missing = [node_id for node_id in node_ids if node_id not in tracks]
        if missing:
            raise KeyError(f"unknown node {', '.join(missing)}")
        offsets = np.atleast_1d(np.asarray(offsets_s, dtype=np.float64))
        states = [tracks[node_id](offsets) for node_id in node_ids]
        return NodeStates(
            ecef_m=np.stack([position for position, _ in states], axis=1),
            boresight=np.stack([boresight for _, boresight in states], axis=1),
            is_ground=np.array([ground[node_id] for node_id in node_ids], dtype=np.bool_),
        )

    return provide
