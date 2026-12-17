"""Resolve plan hops and carriers against the scenario catalogue (ADR-E2EPS-025).

The link class of a hop follows from the kinds of its two nodes, and fixes its technology, the interfaces it uses and
its impairments. A node where the technology changes (RF in, optical out or the reverse) regenerates the signal.
"""

from collections.abc import Sequence
from itertools import pairwise
from typing import NamedTuple

import numpy as np

from e2eps.evaluator.models import LinkSettings
from e2eps.scenario.models import (
    OPTICAL_LINK_CLASSES,
    Gateway,
    GatewaySubtype,
    LinkClass,
    LinkTechnology,
    OpticalTerminal,
    PayloadType,
    RfAntenna,
    Satellite,
    Scenario,
    UserTerminal,
)
from e2eps_perf.modcod import ModcodTable, make_modcod_table
from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray

AnyNode = UserTerminal | Gateway | Satellite
Interface = RfAntenna | OpticalTerminal


class HopLink(NamedTuple):
    link_class: LinkClass
    technology: LinkTechnology
    tx_interface: Interface
    rx_interface: Interface


def technology_of(link_class: LinkClass) -> LinkTechnology:
    return LinkTechnology.OPTICAL if link_class in OPTICAL_LINK_CLASSES else LinkTechnology.RF


def _ground_link_class(ground: UserTerminal | Gateway, *, uplink: bool) -> LinkClass:
    if isinstance(ground, UserTerminal):
        return LinkClass.USER_UPLINK if uplink else LinkClass.USER_DOWNLINK
    if ground.subtype is GatewaySubtype.OPTICAL_GROUND_STATION:
        return LinkClass.OPTICAL_FEEDER_UPLINK if uplink else LinkClass.OPTICAL_FEEDER_DOWNLINK
    return LinkClass.FEEDER_UPLINK if uplink else LinkClass.FEEDER_DOWNLINK


def link_class(tx: AnyNode, rx: AnyNode) -> LinkClass:
    """Class of the hop ``tx -> rx``. Ground-to-ground hops are outside the E2EPS scope."""
    if isinstance(tx, Satellite) and isinstance(rx, Satellite):
        return LinkClass.ISL
    if isinstance(rx, Satellite) and not isinstance(tx, Satellite):
        return _ground_link_class(tx, uplink=True)
    if isinstance(tx, Satellite) and not isinstance(rx, Satellite):
        return _ground_link_class(rx, uplink=False)
    raise ValueError(f"hop {tx.id}->{rx.id} between ground nodes is not supported")


def _interface(node: AnyNode, *, link_class: LinkClass) -> Interface:
    candidates: dict[LinkClass, Interface | None]
    if isinstance(node, UserTerminal):
        candidates = {LinkClass.USER_UPLINK: node.antenna, LinkClass.USER_DOWNLINK: node.antenna}
    elif isinstance(node, Gateway):
        candidates = {
            LinkClass.FEEDER_UPLINK: node.rf_antenna,
            LinkClass.FEEDER_DOWNLINK: node.rf_antenna,
            LinkClass.OPTICAL_FEEDER_UPLINK: node.optical_terminal,
            LinkClass.OPTICAL_FEEDER_DOWNLINK: node.optical_terminal,
        }
    else:
        feeder, optical = node.feeder_antenna, node.optical_terminal
        candidates = {
            LinkClass.USER_UPLINK: node.user_antenna,
            LinkClass.USER_DOWNLINK: node.user_antenna,
            LinkClass.FEEDER_UPLINK: feeder,
            LinkClass.FEEDER_DOWNLINK: feeder,
            LinkClass.OPTICAL_FEEDER_UPLINK: optical,
            LinkClass.OPTICAL_FEEDER_DOWNLINK: optical,
            LinkClass.ISL: optical,
        }
    interface = candidates.get(link_class)
    if interface is None:
        raise ValueError(f"node {node.id} has no interface for {link_class.value}")
    return interface


def hop_link(tx: AnyNode, rx: AnyNode) -> HopLink:
    """Class, technology and the transmit and receive interfaces of the hop ``tx -> rx``."""
    hop_class = link_class(tx, rx)
    return HopLink(
        link_class=hop_class,
        technology=technology_of(hop_class),
        tx_interface=_interface(tx, link_class=hop_class),
        rx_interface=_interface(rx, link_class=hop_class),
    )


def optical_capacity_bps(link: HopLink) -> float:
    """Data rate of an optical link: the slower of its two terminals (ADR-E2EPS-039)."""
    tx, rx = link.tx_interface, link.rx_interface
    if not (isinstance(tx, OpticalTerminal) and isinstance(rx, OpticalTerminal)):
        raise ValueError(f"{link.link_class.value} is not an optical link")
    return min(tx.data_rate_bps, rx.data_rate_bps)


def path_links(nodes: Sequence[str], *, scenario: Scenario) -> list[HopLink]:
    """One ``HopLink`` per hop of a path given in signal-flow order."""
    return [hop_link(scenario.node(tx), scenario.node(rx)) for tx, rx in pairwise(nodes)]


def regeneration_mask_for(nodes: Sequence[str], *, scenario: Scenario) -> BoolArray:
    """Hop ``i`` regenerates at ``nodes[i + 1]`` when that node is a regenerative satellite or the next hop uses another
    technology (ADR-E2EPS-017, 025)."""
    technologies = [link.technology for link in path_links(nodes, scenario=scenario)]
    changes = [current != following for current, following in pairwise(technologies)] + [False]
    regenerative = [_is_regenerative(scenario.node(node)) for node in nodes[1:]]
    return np.array([a or b for a, b in zip(regenerative, changes, strict=True)], dtype=np.bool_)


def _is_regenerative(node: AnyNode) -> bool:
    return isinstance(node, Satellite) and node.payload is PayloadType.REGENERATIVE


def impairment_loss_db(nodes: Sequence[str], *, scenario: Scenario) -> FloatArray:
    """Fixed rain plus atmospheric loss of every hop, shape (hops,)."""
    links = path_links(nodes, scenario=scenario)
    return np.array([scenario.impairment(link.link_class).loss_db for link in links], dtype=np.float64)


def node_loss(nodes: Sequence[str], *, scenario: Scenario) -> FloatArray:
    """Packet loss probability of every path node, shape (nodes,) (ADR-E2EPS-024)."""
    return np.array([scenario.node(node).loss_rate for node in nodes], dtype=np.float64)


def modcod_table_of(carrier_id: str, *, scenario: Scenario) -> ModcodTable:
    spec = scenario.modcod_table(scenario.carrier(carrier_id).modcod_table_id)
    return make_modcod_table(required_sinr_db=spec.required_sinr_db, bits_per_symbol=spec.bits_per_symbol)


def link_settings(carrier_id: str, *, scenario: Scenario) -> LinkSettings:
    """Evaluator settings of a carrier."""
    carrier = scenario.carrier(carrier_id)
    return LinkSettings(
        bandwidth_hz=carrier.bandwidth_hz,
        rolloff=carrier.rolloff,
        modcod_table=modcod_table_of(carrier_id, scenario=scenario),
        implementation_loss_db=carrier.implementation_loss_db,
        packet_bits=carrier.packet_bits,
    )
