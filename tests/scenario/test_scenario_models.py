from typing import Any

import pytest
from pydantic import ValidationError

from e2eps.scenario.models import (
    Gateway,
    LinkClass,
    LinkImpairment,
    ModcodTableSpec,
    Satellite,
    Scenario,
    UserTerminal,
    _check_unique,
    _find,
)

UT1, UT2, GW1, OGS1, SAT1, SAT2 = range(6)


def test_valid_scenario_parses_node_kinds_and_lookups(scenario: Scenario) -> None:
    assert [type(node).__name__ for node in scenario.nodes] == [
        "UserTerminal",
        "UserTerminal",
        "Gateway",
        "Gateway",
        "Satellite",
        "Satellite",
    ]
    assert scenario.node("gw1").loss_rate == 0.01
    assert scenario.carrier("c1").packet_bits == 12_000.0
    assert scenario.modcod_table("dvbs2x").bits_per_symbol == (0.5, 1.5, 3.0)
    assert scenario.impairment(LinkClass.USER_DOWNLINK).loss_db == 3.5
    assert scenario.impairment(LinkClass.ISL) == LinkImpairment()


def test_lookups_reject_unknown_ids(scenario: Scenario) -> None:
    with pytest.raises(KeyError, match="unknown node x"):
        scenario.node("x")
    with pytest.raises(KeyError, match="unknown carrier x"):
        scenario.carrier("x")
    with pytest.raises(KeyError, match="unknown MODCOD table x"):
        scenario.modcod_table("x")


def test_find_returns_the_item_with_the_id(scenario: Scenario) -> None:
    assert _find(scenario.carriers, "c1", what="carrier") is scenario.carriers[0]


def test_check_unique_lists_duplicates() -> None:
    _check_unique(["a", "b"], what="node")
    with pytest.raises(ValueError, match="duplicate node id: a, b"):
        _check_unique(["b", "a", "a", "b", "c"], what="node")


def test_terminal_antenna_must_match_its_fixed_subtype(raw_scenario: dict[str, Any]) -> None:
    node = raw_scenario["nodes"][UT1]
    with pytest.raises(ValidationError, match="needs a phased_array antenna"):
        UserTerminal.model_validate(node | {"subtype": "fixed_phased_array"})
    assert UserTerminal.model_validate(node | {"subtype": "fixed_phased_array", "antenna": raw_scenario["nodes"][UT2]["antenna"]})


def test_motion_is_required_for_maritime_terminals_only(raw_scenario: dict[str, Any]) -> None:
    maritime = raw_scenario["nodes"][UT2]
    with pytest.raises(ValidationError, match="motion is required"):
        UserTerminal.model_validate(maritime | {"motion": None})
    with pytest.raises(ValidationError, match="motion is required"):
        UserTerminal.model_validate(raw_scenario["nodes"][UT1] | {"motion": maritime["motion"]})


def test_gateway_interfaces_must_match_its_subtype(raw_scenario: dict[str, Any]) -> None:
    rf, optical = raw_scenario["nodes"][GW1], raw_scenario["nodes"][OGS1]
    with pytest.raises(ValidationError, match="rf_gateway has only rf_antenna"):
        Gateway.model_validate(rf | {"optical_terminal": optical["optical_terminal"]})
    with pytest.raises(ValidationError, match="rf_gateway has only rf_antenna"):
        Gateway.model_validate(optical | {"rf_antenna": rf["rf_antenna"]})
    with pytest.raises(ValidationError, match="rf_gateway has only rf_antenna"):
        Gateway.model_validate(rf | {"rf_antenna": None})


def test_satellite_needs_an_interface(raw_scenario: dict[str, Any]) -> None:
    with pytest.raises(ValidationError, match="at least one link interface"):
        Satellite.model_validate(
            raw_scenario["nodes"][SAT1] | {"user_antenna": None, "feeder_antenna": None, "optical_terminal": None}
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [("loss_rate", 1.5), ("processing_delay_s", -1.0)],
)
def test_node_rejects_out_of_range_values(raw_scenario: dict[str, Any], field: str, value: float) -> None:
    with pytest.raises(ValidationError):
        Satellite.model_validate(raw_scenario["nodes"][SAT1] | {field: value})


def test_modcod_table_checks_lengths_and_order() -> None:
    with pytest.raises(ValidationError, match="one bits_per_symbol"):
        ModcodTableSpec(id="t", required_sinr_db=(1.0, 2.0), bits_per_symbol=(1.0,))
    with pytest.raises(ValidationError, match="strictly increasing"):
        ModcodTableSpec(id="t", required_sinr_db=(2.0, 2.0), bits_per_symbol=(1.0, 2.0))


def test_scenario_rejects_duplicates_unknown_tables_and_optical_c_over_i(raw_scenario: dict[str, Any]) -> None:
    nodes = raw_scenario["nodes"]
    with pytest.raises(ValidationError, match="duplicate node id: ut1"):
        Scenario.model_validate(raw_scenario | {"nodes": [*nodes, nodes[UT1]]})
    carrier = raw_scenario["carriers"][0]
    with pytest.raises(ValidationError, match="duplicate carrier id: c1"):
        Scenario.model_validate(raw_scenario | {"carriers": [carrier, carrier]})
    with pytest.raises(ValidationError, match="unknown MODCOD table nope"):
        Scenario.model_validate(raw_scenario | {"carriers": [carrier | {"modcod_table_id": "nope"}]})
    table = raw_scenario["modcod_tables"][0]
    with pytest.raises(ValidationError, match="duplicate MODCOD table id"):
        Scenario.model_validate(raw_scenario | {"modcod_tables": [table, table]})
    with pytest.raises(ValidationError, match="isl is optical"):
        Scenario.model_validate(raw_scenario | {"impairments": {"isl": {"c_over_i_db": 20.0}}})
