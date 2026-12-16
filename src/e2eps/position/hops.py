"""Per-hop geometry of a path from the states of its nodes in signal-flow order (ADR-E2EPS-026)."""

from dataclasses import dataclass

import numpy as np

from e2eps.geometry.visibility import clears_ellipsoid, distance_m, elevation_rad, off_axis_rad
from e2eps.position.provider import NodeStates
from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray


@dataclass(frozen=True, eq=False)
class HopGeometry:
    """Geometry of each hop at each step, shape (steps, hops).

    ``elevation_rad`` is seen from the ground end of the hop (NaN between satellites). ``tx_off_axis_rad`` and
    ``rx_off_axis_rad`` are the angles from each end's boresight (zenith on the ground, nadir in space).
    """

    distance_m: FloatArray
    elevation_rad: FloatArray
    line_of_sight: BoolArray
    tx_off_axis_rad: FloatArray
    rx_off_axis_rad: FloatArray


def path_geometry(states: NodeStates, *, grazing_altitude_m: float = 0.0) -> HopGeometry:
    """Hop ``i`` goes from node ``i`` to node ``i + 1``. A ground end needs the other end above its horizon; a hop
    between satellites must clear the ellipsoid raised by ``grazing_altitude_m``."""
    tx, rx = states.ecef_m[:, :-1], states.ecef_m[:, 1:]
    tx_boresight, rx_boresight = states.boresight[:, :-1], states.boresight[:, 1:]
    tx_ground, rx_ground = states.is_ground[:-1], states.is_ground[1:]
    elevation = np.where(
        tx_ground,
        elevation_rad(tx, rx, up=tx_boresight),
        np.where(rx_ground, elevation_rad(rx, tx, up=rx_boresight), np.nan),
    )
    space_only = ~(tx_ground | rx_ground)
    line_of_sight = np.where(
        space_only, clears_ellipsoid(tx, rx, grazing_altitude_m=grazing_altitude_m), np.nan_to_num(elevation) >= 0.0
    )
    return HopGeometry(
        distance_m=distance_m(tx, rx),
        elevation_rad=elevation,
        line_of_sight=line_of_sight,
        tx_off_axis_rad=off_axis_rad(tx, rx, boresight=tx_boresight),
        rx_off_axis_rad=off_axis_rad(rx, tx, boresight=rx_boresight),
    )
