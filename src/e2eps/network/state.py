"""Network State Builder: per-hop radio state of plan paths from the scenario catalogue and node positions
(ADR-E2EPS-027).

RF hops: EIRP from the plan's transmit power (scaled down when the transmitting interface exceeds its power budget),
phased-array scan loss at both ends, free-space loss, fixed rain and atmospheric losses and the receiver's G/T give
``C/T``; noise is ``k * Rs``; a fixed C/I adds interference. Optical hops are up or down from their power budget and
cap the path at the terminals' data rate, without MODCOD or SINR.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike

from e2eps.evaluator.models import PathInputs
from e2eps.interference.delta import combine_interference, plan_delta_interference_w
from e2eps.link.budget import (
    carrier_over_temperature_w_per_k,
    eirp_dbw,
    fixed_interference_w,
    free_space_loss_db,
    noise_over_temperature_w_per_k,
    optical_received_dbm,
    power_scale,
    scan_loss_db,
    wavelength_m,
)
from e2eps.plan.adaptor import EntrySchedule, PathTopology, primary_link_power
from e2eps.plan.models import InterferenceMode
from e2eps.position.hops import HopGeometry, path_geometry
from e2eps.position.provider import PositionProvider
from e2eps.scenario.adaptor import AnyNode, HopLink, hop_link, node_loss, path_links, regeneration_mask_for
from e2eps.scenario.models import (
    AntennaType,
    Carrier,
    Gateway,
    LinkClass,
    LinkImpairment,
    LinkTechnology,
    OpticalTerminal,
    RfAntenna,
    Scenario,
    UserTerminal,
)
from e2eps_perf.sinr import BoolArray
from e2eps_perf.throughput import symbol_rate_baud
from e2eps_perf.units import FloatArray

InterfaceKey = tuple[str, str]

_USER_CLASSES = frozenset({LinkClass.USER_UPLINK, LinkClass.USER_DOWNLINK})

_MODE_SOURCES = {
    InterferenceMode.COMPUTED: (True, False),
    InterferenceMode.COMPUTED_PLUS_DELTA: (True, True),
    InterferenceMode.DELTA_ONLY: (False, True),
}


@dataclass(frozen=True, eq=False)
class _HopState:
    """Radio state of one hop at each step, shape (steps,)."""

    carrier_w: FloatArray
    noise_w: FloatArray
    interference_w: FloatArray
    up: BoolArray
    cap_bps: FloatArray


def interface_key(transmitter: str, *, link_class: LinkClass) -> InterfaceKey:
    """The transmitting interface of a hop: a node's user antenna and its feeder antenna have separate budgets."""
    return (transmitter, "user" if link_class in _USER_CLASSES else "feeder")


def rf_power_w(schedules: Sequence[EntrySchedule], *, scenario: Scenario, step_count: int) -> dict[InterfaceKey, FloatArray]:
    """Power each RF transmitting interface allocates to carriers at each step, shape (steps,).

    Primary paths of every beam count (``primary_link_power``); a link shared by terminals counts once per carrier.
    """
    total: dict[InterfaceKey, FloatArray] = {}
    for schedule in schedules:
        for (transmitter, receiver), watts in primary_link_power(schedule).items():
            link = hop_link(scenario.node(transmitter), scenario.node(receiver))
            if link.technology is LinkTechnology.RF:
                key = interface_key(transmitter, link_class=link.link_class)
                total.setdefault(key, np.zeros(step_count))[schedule.steps] += watts
    return total


def hop_min_elevation_rad(tx: AnyNode, rx: AnyNode) -> float:
    """Minimum elevation of a hop's ground end; -inf for an ISL."""
    ground = next((node for node in (tx, rx) if isinstance(node, UserTerminal | Gateway)), None)
    return -np.inf if ground is None else float(np.deg2rad(ground.min_elevation_deg))


def geometry_up(elevation_rad: FloatArray, *, line_of_sight: BoolArray, min_elevation_rad: float) -> BoolArray:
    """Line of sight and, for a hop with a ground end, elevation at or above the minimum (NaN for ISLs passes)."""
    return line_of_sight & (np.nan_to_num(elevation_rad, nan=np.inf) >= min_elevation_rad)


def scan_reachable(antenna: RfAntenna, *, off_axis_rad: FloatArray) -> BoolArray:
    """Whether the antenna can point at ``off_axis_rad``: a dish tracks anywhere, a phased array up to ``max_scan_deg``."""
    if antenna.antenna_type is AntennaType.DISH:
        return np.ones(off_axis_rad.shape, dtype=np.bool_)
    return off_axis_rad <= np.deg2rad(antenna.max_scan_deg)


def _scan(antenna: RfAntenna, *, off_axis_rad: FloatArray) -> tuple[FloatArray, BoolArray]:
    """Scan loss in dB and whether the antenna can point there; a dish tracks without loss."""
    reachable = scan_reachable(antenna, off_axis_rad=off_axis_rad)
    if antenna.antenna_type is AntennaType.DISH:
        return np.zeros_like(off_axis_rad), reachable
    return scan_loss_db(off_axis_rad, exponent=antenna.scan_loss_exponent), reachable


def _rf_hop(
    tx: RfAntenna,
    rx: RfAntenna,
    *,
    carrier: Carrier,
    tx_power_w: FloatArray,
    distance_m: FloatArray,
    tx_off_axis_rad: FloatArray,
    rx_off_axis_rad: FloatArray,
    impairment: LinkImpairment,
) -> _HopState:
    tx_scan, tx_reachable = _scan(tx, off_axis_rad=tx_off_axis_rad)
    rx_scan, rx_reachable = _scan(rx, off_axis_rad=rx_off_axis_rad)
    loss = free_space_loss_db(distance_m=distance_m, wavelength_m=wavelength_m(carrier.center_frequency_hz))
    carrier_w = carrier_over_temperature_w_per_k(
        eirp_dbw=eirp_dbw(tx_power_w=tx_power_w, tx_gain_dbi=tx.tx_gain_dbi, scan_loss_db=tx_scan),
        loss_db=loss + impairment.loss_db + rx_scan,
        gt_db_per_k=rx.gt_db_per_k,
    )
    carrier_w = np.where(tx_reachable & rx_reachable, carrier_w, 0.0)
    noise = noise_over_temperature_w_per_k(
        symbol_rate_baud=float(symbol_rate_baud(bandwidth_hz=carrier.bandwidth_hz, rolloff=carrier.rolloff))
    )
    return _HopState(
        carrier_w=carrier_w,
        noise_w=np.full(carrier_w.shape, noise),
        interference_w=fixed_interference_w(carrier_w, c_over_i_db=impairment.c_over_i_db),
        up=tx_reachable & rx_reachable,
        cap_bps=np.full(carrier_w.shape, np.inf),
    )


def _optical_hop(tx: OpticalTerminal, rx: OpticalTerminal, *, distance_m: FloatArray, impairment: LinkImpairment) -> _HopState:
    """Up when within both terminals' range and the received power reaches the receiver's sensitivity. The hop is
    noise-free for the SINR chain (it always sits in its own regenerative segment) and caps the rate."""
    loss = (
        free_space_loss_db(distance_m=distance_m, wavelength_m=tx.wavelength_nm * 1e-9)
        + tx.pointing_loss_db
        + rx.pointing_loss_db
        + impairment.loss_db
    )
    received = optical_received_dbm(tx_power_w=tx.tx_power_w, tx_gain_db=tx.tx_gain_db, rx_gain_db=rx.rx_gain_db, loss_db=loss)
    up = (distance_m <= min(tx.max_range_m, rx.max_range_m)) & (received >= rx.rx_sensitivity_dbm)
    return _HopState(
        carrier_w=np.full(distance_m.shape, np.inf),
        noise_w=np.zeros(distance_m.shape),
        interference_w=np.zeros(distance_m.shape),
        up=up,
        cap_bps=np.full(distance_m.shape, min(tx.data_rate_bps, rx.data_rate_bps)),
    )


def _hop_state(
    link: HopLink,
    *,
    hop: int,
    carrier: Carrier,
    tx_power_w: FloatArray,
    geometry: HopGeometry,
    impairment: LinkImpairment,
) -> _HopState:
    if isinstance(link.tx_interface, RfAntenna) and isinstance(link.rx_interface, RfAntenna):
        return _rf_hop(
            link.tx_interface,
            link.rx_interface,
            carrier=carrier,
            tx_power_w=tx_power_w,
            distance_m=geometry.distance_m[:, hop],
            tx_off_axis_rad=geometry.tx_off_axis_rad[:, hop],
            rx_off_axis_rad=geometry.rx_off_axis_rad[:, hop],
            impairment=impairment,
        )
    if isinstance(link.tx_interface, OpticalTerminal) and isinstance(link.rx_interface, OpticalTerminal):
        return _optical_hop(link.tx_interface, link.rx_interface, distance_m=geometry.distance_m[:, hop], impairment=impairment)
    raise ValueError(f"hop {hop} mixes RF and optical interfaces")


def check_optical_deltas(path: PathTopology, *, links: Sequence[HopLink]) -> None:
    """Optical hops take no plan interference delta on either side (ADR-E2EPS-028)."""
    for hop, link in enumerate(links):
        if link.technology is LinkTechnology.OPTICAL and not (
            np.isnan(path.tx_delta_db[hop]) and np.isnan(path.rx_delta_db[hop])
        ):
            raise ValueError(f"hop {path.nodes[hop]}->{path.nodes[hop + 1]} is optical and takes no interference delta")


def path_power_scale(
    path: PathTopology, *, scenario: Scenario, rf_power: dict[InterfaceKey, FloatArray], steps: ArrayLike
) -> FloatArray:
    """Budget scale of each hop's transmitter at the given steps, shape (steps, hops); optical hops are unscaled.

    A backup path's own power counts when its transmitter allocates less on primary paths.
    """
    step_index = np.asarray(steps, dtype=np.int64)
    columns = []
    links = path_links(path.nodes, scenario=scenario)
    for transmitter, link, watts in zip(path.nodes[:-1], links, path.tx_power_w, strict=True):
        if not isinstance(link.tx_interface, RfAntenna):
            columns.append(np.ones(step_index.size))
            continue
        key = interface_key(transmitter, link_class=link.link_class)
        allocated = rf_power[key][step_index] if key in rf_power else np.zeros(step_index.size)
        columns.append(power_scale(allocated_w=np.maximum(allocated, watts), budget_w=link.tx_interface.power_budget_w))
    return np.stack(columns, axis=-1)


def build_path_inputs(
    path: PathTopology,
    *,
    scenario: Scenario,
    carrier_id: str,
    geometry: HopGeometry,
    power_scale: FloatArray,
    offered_bps: ArrayLike,
    interference_mode: InterferenceMode = InterferenceMode.DELTA_ONLY,
    interference_w: ArrayLike = 0.0,
) -> PathInputs:
    """``PathInputs`` of one plan path over its steps.

    Interference is the fixed C/I of the scenario plus, per ``interference_mode``, the computed ``interference_w``
    (steps, hops, in the budget's ``C/T`` units) and the plan deltas of the path (ADR-E2EPS-028).
    """
    carrier = scenario.carrier(carrier_id)
    nodes = [scenario.node(node) for node in path.nodes]
    links = path_links(path.nodes, scenario=scenario)
    check_optical_deltas(path, links=links)
    states = []
    for hop, link in enumerate(links):
        state = _hop_state(
            link,
            hop=hop,
            carrier=carrier,
            tx_power_w=path.tx_power_w[hop] * power_scale[:, hop],
            geometry=geometry,
            impairment=scenario.impairment(link.link_class),
        )
        visible = geometry_up(
            geometry.elevation_rad[:, hop],
            line_of_sight=geometry.line_of_sight[:, hop],
            min_elevation_rad=hop_min_elevation_rad(nodes[hop], nodes[hop + 1]),
        )
        states.append((state, visible))

    def _stack(values: list[FloatArray]) -> FloatArray:
        return np.stack(values, axis=-1)

    noise = _stack([state.noise_w for state, _ in states])
    use_computed, use_delta = _MODE_SOURCES[interference_mode]
    added = combine_interference(
        computed_w=interference_w,
        delta_w=plan_delta_interference_w(noise_w=noise, tx_delta_db=path.tx_delta_db, rx_delta_db=path.rx_delta_db),
        use_computed=use_computed,
        use_delta=use_delta,
    )
    return PathInputs(
        carrier_w=_stack([state.carrier_w for state, _ in states]),
        noise_w=noise,
        interference_w=_stack([state.interference_w for state, _ in states]) + added,
        distance_m=geometry.distance_m,
        hop_up=np.stack([state.up & up for state, up in states], axis=-1),
        regenerates_after=regeneration_mask_for(path.nodes, scenario=scenario),
        processing_s=np.array([node.processing_delay_s for node in nodes[1:]], dtype=np.float64),
        offered_bps=np.broadcast_to(np.asarray(offered_bps, dtype=np.float64), geometry.distance_m.shape[:1]),
        node_loss=node_loss(path.nodes, scenario=scenario),
        capacity_cap_bps=_stack([state.cap_bps for state, _ in states]),
    )


def build_entry_inputs(
    schedule: EntrySchedule,
    *,
    scenario: Scenario,
    provider: PositionProvider,
    offsets_s: FloatArray,
    rf_power: dict[InterfaceKey, FloatArray],
) -> tuple[tuple[PathInputs, ...], ...]:
    """``PathInputs`` of every path of every terminal of an entry, over the entry's steps, in schedule order."""
    offsets = offsets_s[schedule.steps]
    return tuple(
        tuple(
            build_path_inputs(
                path,
                scenario=scenario,
                carrier_id=schedule.carrier_id,
                geometry=path_geometry(
                    provider(path.nodes, offsets_s=offsets), grazing_altitude_m=scenario.isl_grazing_altitude_m
                ),
                power_scale=path_power_scale(path, scenario=scenario, rf_power=rf_power, steps=schedule.steps),
                offered_bps=terminal.demand_bps,
                interference_mode=schedule.interference_mode,
            )
            for path in terminal.paths
        )
        for terminal in schedule.terminals
    )
