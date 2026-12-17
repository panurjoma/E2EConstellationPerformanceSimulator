"""Asset usage series of satellite and gateway interfaces from the scheduled plan and the evaluator outputs
(ADR-E2EPS-030).

RF power (transmit) and RF bandwidth (transmit and receive) follow what the plan allocates on primary paths at every
scheduled step, whether the link is up or not. Bandwidth counts each carrier once per interface, so frequency reuse
across beams is not double counted. Optical capacity belongs to a link, not to a pool of terminals: each optical link
of the plan is an asset at both ends (port ``optical:<peer>``), used by the throughput the terminals' serving paths
carry over it against the link's data rate (ADR-E2EPS-039). User terminals are not assets here.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

import numpy as np

from e2eps.evaluator.models import IntArray, TerminalPerformance
from e2eps.network.state import interface_key
from e2eps.pipeline.optical import plan_optical_links
from e2eps.plan.adaptor import EntrySchedule, primary_link_power
from e2eps.scenario.adaptor import AnyNode, HopLink, Interface, hop_link
from e2eps.scenario.models import Gateway, LinkTechnology, RfAntenna, Satellite, Scenario
from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray

OPTICAL_PORT = "optical"


class Direction(str, Enum):
    TX = "tx"
    RX = "rx"


class Resource(str, Enum):
    """Used amount of an interface: RF power in W, RF bandwidth in Hz, optical throughput in bit/s."""

    POWER = "power"
    BANDWIDTH = "bandwidth"
    THROUGHPUT = "throughput"


@dataclass(frozen=True, order=True)
class AssetKey:
    node_kind: str
    node_id: str
    port: str
    direction: Direction
    resource: Resource


@dataclass(frozen=True, eq=False)
class UsageSeries:
    """Use of one resource of an interface at each step, shape (steps,); ``capacity`` is NaN when unknown."""

    key: AssetKey
    used: FloatArray
    capacity: float


SideKey = tuple[str, str, Direction]


def optical_port(peer: str) -> str:
    """Port of one optical link at a node, named after the node at the other end."""
    return f"{OPTICAL_PORT}:{peer}"


def port_of(node_id: str, *, link: HopLink, peer: str) -> str:
    """Interface of a node on a hop: its user or feeder antenna for RF, its optical link to ``peer`` otherwise."""
    if link.technology is LinkTechnology.OPTICAL:
        return optical_port(peer)
    return interface_key(node_id, link_class=link.link_class)[1]


def node_ports(node: AnyNode) -> dict[str, Interface]:
    """Asset interfaces of a satellite or gateway by port; user terminals have none."""
    if isinstance(node, Satellite):
        candidates = {"user": node.user_antenna, "feeder": node.feeder_antenna, OPTICAL_PORT: node.optical_terminal}
    elif isinstance(node, Gateway):
        candidates = {"feeder": node.rf_antenna, OPTICAL_PORT: node.optical_terminal}
    else:
        return {}
    return {port: interface for port, interface in candidates.items() if interface is not None}


def capacity_of(interface: RfAntenna, *, resource: Resource) -> float:
    """Power budget or available bandwidth (NaN when not given) of an RF antenna."""
    if resource is Resource.POWER:
        return interface.power_budget_w
    return interface.available_bandwidth_hz if interface.available_bandwidth_hz is not None else float("nan")


RF_RESOURCES = ((Direction.TX, Resource.POWER), (Direction.TX, Resource.BANDWIDTH), (Direction.RX, Resource.BANDWIDTH))


def _empty_usage(scenario: Scenario, *, step_count: int) -> dict[AssetKey, UsageSeries]:
    """Every RF antenna of every satellite and gateway at zero use, idle ones included."""
    usage = {}
    for node in scenario.nodes:
        for port, interface in node_ports(node).items():
            if not isinstance(interface, RfAntenna):
                continue
            for direction, resource in RF_RESOURCES:
                key = AssetKey(node_kind=node.kind, node_id=node.id, port=port, direction=direction, resource=resource)
                usage[key] = UsageSeries(key=key, used=np.zeros(step_count), capacity=capacity_of(interface, resource=resource))
    return usage


def _optical_link_keys(tx: str, rx: str, *, scenario: Scenario) -> tuple[AssetKey, AssetKey]:
    """Transmit end at ``tx`` and receive end at ``rx`` of the optical link ``tx -> rx``."""
    return (
        _key(scenario, tx, port=optical_port(rx), direction=Direction.TX, resource=Resource.THROUGHPUT),
        _key(scenario, rx, port=optical_port(tx), direction=Direction.RX, resource=Resource.THROUGHPUT),
    )


def _empty_optical_usage(
    usage: dict[AssetKey, UsageSeries], schedules: Sequence[EntrySchedule], *, scenario: Scenario, step_count: int
) -> None:
    """Both ends of every optical link of the plan at zero use, against the link's data rate."""
    for (tx, rx), capacity in plan_optical_links(schedules, scenario=scenario).items():
        for key in _optical_link_keys(tx, rx, scenario=scenario):
            usage[key] = UsageSeries(key=key, used=np.zeros(step_count), capacity=capacity)


def _hop_sides(tx: str, rx: str) -> tuple[tuple[str, Direction], tuple[str, Direction]]:
    return (tx, Direction.TX), (rx, Direction.RX)


def _add(usage: dict[AssetKey, UsageSeries], key: AssetKey, *, steps: IntArray, amount: FloatArray | float) -> None:
    """Add to an asset's use; user-terminal sides are not assets and are skipped."""
    if key in usage:
        usage[key].used[steps] += amount


def _key(scenario: Scenario, node_id: str, *, port: str, direction: Direction, resource: Resource) -> AssetKey:
    kind = scenario.node(node_id).kind
    return AssetKey(node_kind=kind, node_id=node_id, port=port, direction=direction, resource=resource)


def carrier_masks(
    schedules: Sequence[EntrySchedule], *, scenario: Scenario, step_count: int
) -> dict[SideKey, dict[str, BoolArray]]:
    """Steps at which each RF interface side ``(node, port, direction)`` carries each carrier on a primary path."""
    masks: dict[SideKey, dict[str, BoolArray]] = {}
    for schedule in schedules:
        for tx, rx in primary_link_power(schedule):
            link = hop_link(scenario.node(tx), scenario.node(rx))
            if link.technology is not LinkTechnology.RF:
                continue
            for node_id, direction in _hop_sides(tx, rx):
                peer = rx if direction is Direction.TX else tx
                carriers = masks.setdefault((node_id, port_of(node_id, link=link, peer=peer), direction), {})
                carriers.setdefault(schedule.carrier_id, np.zeros(step_count, dtype=np.bool_))[schedule.steps] = True
    return masks


def _rf_usage(
    usage: dict[AssetKey, UsageSeries], schedules: Sequence[EntrySchedule], *, scenario: Scenario, step_count: int
) -> None:
    for schedule in schedules:
        for (tx, rx), watts in primary_link_power(schedule).items():
            link = hop_link(scenario.node(tx), scenario.node(rx))
            if link.technology is LinkTechnology.RF:
                key = _key(scenario, tx, port=port_of(tx, link=link, peer=rx), direction=Direction.TX, resource=Resource.POWER)
                _add(usage, key, steps=schedule.steps, amount=watts)
    for (node_id, port, direction), carriers in carrier_masks(schedules, scenario=scenario, step_count=step_count).items():
        key = _key(scenario, node_id, port=port, direction=direction, resource=Resource.BANDWIDTH)
        for carrier_id, mask in carriers.items():
            _add(usage, key, steps=np.flatnonzero(mask), amount=scenario.carrier(carrier_id).bandwidth_hz)


def _optical_usage(
    usage: dict[AssetKey, UsageSeries],
    schedules: Sequence[EntrySchedule],
    *,
    performances: Sequence[TerminalPerformance],
    scenario: Scenario,
) -> None:
    for schedule, performance in zip(schedules, performances, strict=True):
        for member, terminal in enumerate(schedule.terminals):
            for index, path in enumerate(terminal.paths):
                carried = np.where(performance.serving_path[:, member] == index, performance.throughput_bps[:, member], 0.0)
                for tx, rx in zip(path.nodes[:-1], path.nodes[1:], strict=True):
                    link = hop_link(scenario.node(tx), scenario.node(rx))
                    if link.technology is not LinkTechnology.OPTICAL:
                        continue
                    for key in _optical_link_keys(tx, rx, scenario=scenario):
                        _add(usage, key, steps=schedule.steps, amount=carried)


def asset_usage(
    schedules: Sequence[EntrySchedule],
    *,
    performances: Sequence[TerminalPerformance],
    scenario: Scenario,
    step_count: int,
) -> list[UsageSeries]:
    """Usage of every satellite and gateway interface over the run, idle ones included, sorted by key.

    ``performances[i]`` is the evaluator output of ``schedules[i]``, shape (entry steps, terminals).
    """
    usage = _empty_usage(scenario, step_count=step_count)
    _empty_optical_usage(usage, schedules, scenario=scenario, step_count=step_count)
    _rf_usage(usage, schedules, scenario=scenario, step_count=step_count)
    _optical_usage(usage, schedules, performances=performances, scenario=scenario)
    return [usage[key] for key in sorted(usage)]
