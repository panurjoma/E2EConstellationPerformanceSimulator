"""Plan view of a study: node tracks in geodetic coordinates per step and the scheduled paths of each plan entry.

``paths`` of a terminal follow the scheduled order (beams in plan order, then primary and backups), the same order the
``serving_path`` index of the run series refers to. Each satellite also carries one closed orbit ring over a period, in
the Earth-fixed frame of the run epoch, and each path its hops with link class, technology and interfaces.
"""

from collections.abc import Sequence
from itertools import pairwise

import numpy as np
from numpy.typing import ArrayLike
from pydantic import BaseModel, ConfigDict

from e2eps.geometry.orbit import circular_orbit_eci, eci_to_ecef, gmst_rad, orbital_period_s
from e2eps.geometry.wgs84 import SEMI_MAJOR_AXIS_M, ecef_to_geodetic
from e2eps.pipeline.series import finite_list
from e2eps.plan.adaptor import EntrySchedule, schedule_plan, step_offsets_s
from e2eps.plan.models import Plan, TimeBase
from e2eps.position.provider import PositionProvider, keplerian_provider
from e2eps.scenario.adaptor import AnyNode, Interface, hop_link
from e2eps.scenario.models import CircularOrbit, OpticalTerminal, Satellite, Scenario
from e2eps_perf.units import FloatArray


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


ORBIT_SAMPLES = 120


class OrbitRing(_Frozen):
    lat_deg: list[float | None]
    lon_deg: list[float | None]
    alt_m: list[float | None]


class NodeTrack(_Frozen):
    node_id: str
    kind: str
    subtype: str
    lat_deg: list[float | None]
    lon_deg: list[float | None]
    alt_m: list[float | None]
    orbit: OrbitRing | None = None


class InterfaceView(_Frozen):
    """The node interface a hop uses: ``port`` is its field on the node, for example ``user_antenna``."""

    port: str
    technology: str
    antenna_type: str | None = None
    band: str | None = None
    wavelength_nm: float | None = None
    data_rate_bps: float | None = None


class HopView(_Frozen):
    """One hop of a path; ``error`` replaces the link fields when the scenario cannot resolve the hop."""

    tx: str
    rx: str
    link_class: str | None = None
    technology: str | None = None
    tx_interface: InterfaceView | None = None
    rx_interface: InterfaceView | None = None
    error: str | None = None


class PathView(_Frozen):
    beam_id: str
    rank: int
    nodes: list[str]
    hops: list[HopView] = []


class TerminalPaths(_Frozen):
    terminal_id: str
    paths: list[PathView]


class EntryView(_Frozen):
    entry_index: int
    carrier_id: str
    steps: list[int]
    terminals: list[TerminalPaths]


class PlanView(_Frozen):
    offsets_s: list[float]
    nodes: list[NodeTrack]
    entries: list[EntryView]


def geodetic_tracks_deg(ecef_m: ArrayLike) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Latitude and longitude in degrees and altitude in metres of ECEF positions of shape (..., 3)."""
    lat, lon, alt = ecef_to_geodetic(ecef_m)
    return np.rad2deg(lat), np.rad2deg(lon), alt


def node_subtype(node: AnyNode) -> str:
    """Subtype of a ground node, or the payload type of a satellite."""
    return node.payload.value if isinstance(node, Satellite) else node.subtype.value


def orbit_ring_ecef(
    *, radius_m: float, inclination_rad: float, raan_rad: float, rotation_rad: float, samples: int = ORBIT_SAMPLES
) -> FloatArray:
    """Closed ring of ``samples + 1`` Earth-fixed points over one period of a circular orbit, frozen at the Earth
    rotation angle ``rotation_rad``, shape (samples + 1, 3)."""
    offsets = np.linspace(0.0, float(orbital_period_s(radius_m)), samples + 1)
    eci = circular_orbit_eci(
        radius_m=radius_m, inclination_rad=inclination_rad, raan_rad=raan_rad, arg_latitude_rad=0.0, offsets_s=offsets
    )
    return eci_to_ecef(eci, rotation_rad=rotation_rad)


def orbit_ring(orbit: CircularOrbit, *, rotation_rad: float, samples: int = ORBIT_SAMPLES) -> OrbitRing:
    """Geodetic orbit ring of a satellite, with the orbit radius as in the position provider."""
    ecef = orbit_ring_ecef(
        radius_m=SEMI_MAJOR_AXIS_M + orbit.altitude_m,
        inclination_rad=float(np.deg2rad(orbit.inclination_deg)),
        raan_rad=float(np.deg2rad(orbit.raan_deg)),
        rotation_rad=rotation_rad,
        samples=samples,
    )
    lat, lon, alt = geodetic_tracks_deg(ecef)
    return OrbitRing(lat_deg=finite_list(lat), lon_deg=finite_list(lon), alt_m=finite_list(alt))


def node_tracks(
    nodes: Sequence[AnyNode], *, provider: PositionProvider, offsets_s: FloatArray, rotation_rad: float | None = None
) -> list[NodeTrack]:
    """Geodetic track of every node over the steps, with the orbit ring of each satellite when ``rotation_rad`` is
    given."""
    states = provider([node.id for node in nodes], offsets_s=offsets_s)
    lat, lon, alt = geodetic_tracks_deg(states.ecef_m)
    return [
        NodeTrack(
            node_id=node.id,
            kind=node.kind,
            subtype=node_subtype(node),
            lat_deg=finite_list(lat[:, column]),
            lon_deg=finite_list(lon[:, column]),
            alt_m=finite_list(alt[:, column]),
            orbit=orbit_ring(node.orbit, rotation_rad=rotation_rad)
            if isinstance(node, Satellite) and rotation_rad is not None
            else None,
        )
        for column, node in enumerate(nodes)
    ]


def _port(node: AnyNode, interface: Interface) -> str:
    return next(name for name, value in node if value is interface)


def interface_view(node: AnyNode, interface: Interface) -> InterfaceView:
    """Port, technology and the identifying parameters of a node interface."""
    if isinstance(interface, OpticalTerminal):
        return InterfaceView(
            port=_port(node, interface),
            technology="optical",
            wavelength_nm=interface.wavelength_nm,
            data_rate_bps=interface.data_rate_bps,
        )
    return InterfaceView(
        port=_port(node, interface), technology="rf", antenna_type=interface.antenna_type.value, band=interface.band
    )


def hop_view(tx_id: str, rx_id: str, *, scenario: Scenario) -> HopView:
    """Link class, technology and interfaces of the hop ``tx_id -> rx_id``, or the reason it cannot be resolved."""
    try:
        tx, rx = scenario.node(tx_id), scenario.node(rx_id)
        link = hop_link(tx, rx)
    except (KeyError, ValueError) as error:
        return HopView(tx=tx_id, rx=rx_id, error=str(error).strip("'\""))
    return HopView(
        tx=tx_id,
        rx=rx_id,
        link_class=link.link_class.value,
        technology=link.technology.value,
        tx_interface=interface_view(tx, link.tx_interface),
        rx_interface=interface_view(rx, link.rx_interface),
    )


def path_view(*, beam_id: str, rank: int, nodes: Sequence[str], scenario: Scenario | None = None) -> PathView:
    """A scheduled path, with its hops when ``scenario`` is given."""
    hops = [] if scenario is None else [hop_view(tx, rx, scenario=scenario) for tx, rx in pairwise(nodes)]
    return PathView(beam_id=beam_id, rank=rank, nodes=list(nodes), hops=hops)


def entry_view(schedule: EntrySchedule, *, scenario: Scenario | None = None) -> EntryView:
    """Steps and scheduled paths of one plan entry, with hops resolved against ``scenario`` when given."""
    return EntryView(
        entry_index=schedule.entry_index,
        carrier_id=schedule.carrier_id,
        steps=[int(step) for step in schedule.steps],
        terminals=[
            TerminalPaths(
                terminal_id=terminal.terminal_id,
                paths=[
                    path_view(beam_id=path.beam_id, rank=path.rank, nodes=path.nodes, scenario=scenario)
                    for path in terminal.paths
                ],
            )
            for terminal in schedule.terminals
        ],
    )


def plan_view(
    plan: Plan, scenario: Scenario, time_base: TimeBase, *, position_provider: PositionProvider | None = None
) -> PlanView:
    """Node tracks of the whole scenario with satellite orbit rings, and the scheduled entries of the plan with their
    hops, over the run steps."""
    provider = position_provider or keplerian_provider(scenario, epoch_utc=time_base.epoch_utc)
    offsets = step_offsets_s(window_s=time_base.window_s, step_s=time_base.step_s)
    return PlanView(
        offsets_s=[float(offset) for offset in offsets],
        nodes=node_tracks(scenario.nodes, provider=provider, offsets_s=offsets, rotation_rad=gmst_rad(time_base.epoch_utc)),
        entries=[entry_view(schedule, scenario=scenario) for schedule in schedule_plan(plan, time_base=time_base)],
    )
