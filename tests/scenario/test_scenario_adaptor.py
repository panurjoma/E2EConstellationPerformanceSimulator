from typing import Any

import numpy as np
import pytest

from e2eps.scenario.adaptor import (
    _ground_link_class,
    _interface,
    _is_regenerative,
    hop_link,
    impairment_loss_db,
    link_class,
    link_settings,
    modcod_table_of,
    node_loss,
    optical_capacity_bps,
    path_links,
    regeneration_mask_for,
    technology_of,
)
from e2eps.scenario.models import Gateway, LinkClass, LinkTechnology, Satellite, Scenario, UserTerminal


@pytest.mark.parametrize(
    ("tx", "rx", "expected"),
    [
        ("ut1", "sat1", LinkClass.USER_UPLINK),
        ("sat1", "ut2", LinkClass.USER_DOWNLINK),
        ("gw1", "sat1", LinkClass.FEEDER_UPLINK),
        ("sat1", "gw1", LinkClass.FEEDER_DOWNLINK),
        ("ogs1", "sat1", LinkClass.OPTICAL_FEEDER_UPLINK),
        ("sat1", "ogs1", LinkClass.OPTICAL_FEEDER_DOWNLINK),
        ("sat1", "sat2", LinkClass.ISL),
    ],
)
def test_link_class_follows_node_kinds(scenario: Scenario, tx: str, rx: str, expected: LinkClass) -> None:
    assert link_class(scenario.node(tx), scenario.node(rx)) is expected


def test_ground_to_ground_hop_is_rejected(scenario: Scenario) -> None:
    with pytest.raises(ValueError, match="between ground nodes"):
        link_class(scenario.node("ut1"), scenario.node("gw1"))


def test_ground_link_class_by_endpoint_and_direction(scenario: Scenario) -> None:
    terminal, ogs = scenario.node("ut1"), scenario.node("ogs1")
    assert isinstance(terminal, UserTerminal) and isinstance(ogs, Gateway)
    assert _ground_link_class(terminal, uplink=False) is LinkClass.USER_DOWNLINK
    assert _ground_link_class(ogs, uplink=True) is LinkClass.OPTICAL_FEEDER_UPLINK


def test_technology_of_link_class() -> None:
    assert technology_of(LinkClass.ISL) is LinkTechnology.OPTICAL
    assert technology_of(LinkClass.OPTICAL_FEEDER_DOWNLINK) is LinkTechnology.OPTICAL
    assert technology_of(LinkClass.FEEDER_UPLINK) is LinkTechnology.RF


def test_interface_picks_the_node_interface_for_the_class(scenario: Scenario) -> None:
    sat = scenario.node("sat1")
    assert isinstance(sat, Satellite)
    assert _interface(sat, link_class=LinkClass.USER_DOWNLINK) is sat.user_antenna
    assert _interface(sat, link_class=LinkClass.FEEDER_UPLINK) is sat.feeder_antenna
    assert _interface(sat, link_class=LinkClass.ISL) is sat.optical_terminal
    with pytest.raises(ValueError, match="ut1 has no interface for isl"):
        _interface(scenario.node("ut1"), link_class=LinkClass.ISL)


def test_hop_link_rejects_a_satellite_without_the_needed_interface(scenario: Scenario) -> None:
    sat = scenario.node("sat1").model_copy(update={"user_antenna": None})
    with pytest.raises(ValueError, match="sat1 has no interface for user_downlink"):
        hop_link(sat, scenario.node("ut1"))


def test_hop_link_resolves_technology_and_interfaces(scenario: Scenario) -> None:
    link = hop_link(scenario.node("sat1"), scenario.node("ogs1"))

    assert link.link_class is LinkClass.OPTICAL_FEEDER_DOWNLINK
    assert link.technology is LinkTechnology.OPTICAL
    assert link.tx_interface == link.rx_interface


def test_path_links_has_one_link_per_hop(scenario: Scenario) -> None:
    links = path_links(["gw1", "sat1", "sat2", "ut1"], scenario=scenario)

    assert [link.link_class for link in links] == [LinkClass.FEEDER_UPLINK, LinkClass.ISL, LinkClass.USER_DOWNLINK]


@pytest.mark.parametrize(
    ("nodes", "expected"),
    [
        (["ut1", "sat1", "gw1"], [False, False]),
        (["ut1", "sat1", "sat2", "gw1"], [True, True, False]),
        (["ogs1", "sat1", "ut1"], [True, False]),
        (["gw1", "sat2", "ut1"], [True, False]),
    ],
)
def test_regeneration_at_regenerative_payloads_and_technology_changes(
    scenario: Scenario, nodes: list[str], expected: list[bool]
) -> None:
    assert regeneration_mask_for(nodes, scenario=scenario).tolist() == expected


def test_is_regenerative_only_for_regenerative_satellites(scenario: Scenario) -> None:
    assert [_is_regenerative(scenario.node(node)) for node in ("sat1", "sat2", "gw1")] == [False, True, False]


def test_impairment_loss_and_node_loss_per_path(scenario: Scenario) -> None:
    nodes = ["gw1", "sat1", "ut1"]

    assert impairment_loss_db(nodes, scenario=scenario).tolist() == [0.0, 3.5]
    assert node_loss(nodes, scenario=scenario).tolist() == [0.01, 0.02, 0.0]


def test_link_settings_from_the_carrier_and_its_modcod_table(scenario: Scenario) -> None:
    settings = link_settings("c1", scenario=scenario)

    assert settings.bandwidth_hz == 250e6
    assert settings.rolloff == 0.1
    assert settings.packet_bits == 12_000.0
    np.testing.assert_array_equal(settings.modcod_table.bits_per_symbol, [0.5, 1.5, 3.0])
    np.testing.assert_array_equal(modcod_table_of("c1", scenario=scenario).required_sinr_db, [-2.0, 4.0, 10.0])


def test_optical_capacity_is_the_slower_terminal(raw_scenario: dict[str, Any]) -> None:
    sat2 = raw_scenario["nodes"][5]
    raw_scenario["nodes"][5] = sat2 | {"optical_terminal": sat2["optical_terminal"] | {"data_rate_bps": 2.5e9}}
    scenario = Scenario.model_validate(raw_scenario)

    assert optical_capacity_bps(hop_link(scenario.node("sat1"), scenario.node("sat2"))) == 2.5e9
    with pytest.raises(ValueError, match="not an optical link"):
        optical_capacity_bps(hop_link(scenario.node("gw1"), scenario.node("sat1")))
