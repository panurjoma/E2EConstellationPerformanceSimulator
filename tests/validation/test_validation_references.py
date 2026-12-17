from typing import Any

import numpy as np

from e2eps.plan.adaptor import EntrySchedule, PathTopology, TerminalSchedule
from e2eps.plan.models import InterferenceMode, Plan
from e2eps.scenario.models import Scenario
from e2eps.validation.references import (
    _hop_violations,
    _violation,
    entry_reference_violations,
    reference_violations,
    shared_steps,
    terminal_overlap_violations,
)
from e2eps.validation.violations import Rule, Tier


def _entry(carrier: str = "c1", *, terminal: str = "ut1", nodes: tuple[str, ...] = ("gw1", "sat1", "ut1")) -> dict[str, Any]:
    return {
        "carrier_id": carrier,
        "start_utc": "2026-01-01T00:00:00Z",
        "end_utc": "2026-01-01T00:01:00Z",
        "terminals": [{"terminal_id": terminal, "share": 1.0, "demand_bps": 1e6}],
        "beams": [
            {
                "beam_id": "b1",
                "routes": [{"terminal_id": terminal, "path": {"nodes": list(nodes), "tx_power_w": [1.0] * (len(nodes) - 1)}}],
            }
        ],
    }


def _plan(*entries: dict[str, Any]) -> Plan:
    return Plan.model_validate({"plan_id": "p", "design_id": "d", "entries": list(entries)})


def _schedule(carrier: str, terminal: str, steps: list[int]) -> EntrySchedule:
    empty = np.empty(0)
    path = PathTopology(beam_id="b1", nodes=(), tx_power_w=empty, tx_delta_db=empty, rx_delta_db=empty)
    return EntrySchedule(
        carrier_id=carrier,
        entry_index=0,
        steps=np.array(steps),
        terminals=(TerminalSchedule(terminal_id=terminal, share=1.0, demand_bps=1e6, path=path),),
        interference_mode=InterferenceMode.DELTA_ONLY,
    )


def test_violation_is_a_tier_0_record() -> None:
    violation = _violation(Rule.UNKNOWN_NODE, element="gw9", entry_index=2, message="m")
    assert (violation.tier, violation.rule, violation.element, violation.entry_index) == (
        Tier.REFERENCES,
        Rule.UNKNOWN_NODE,
        "gw9",
        2,
    )


def test_hop_violations_flag_unsupported_hops_between_known_nodes(scenario: Scenario) -> None:
    entry = _plan(_entry(nodes=("gw1", "ogs1", "sat1", "gw9", "ut1"))).entries[0]
    violations = _hop_violations(entry, entry_index=0, scenario=scenario)
    assert [(violation.rule, violation.element) for violation in violations] == [(Rule.HOP_INTERFACE, "gw1->ogs1")]
    assert violations[0].message.startswith("entry 0: ")


def test_entry_reference_violations_list_every_missing_reference(scenario: Scenario) -> None:
    entry = _plan(_entry("c9", terminal="ogs1", nodes=("gw9", "sat1", "ogs1"))).entries[0]
    messages = [violation.message for violation in entry_reference_violations(entry, entry_index=0, scenario=scenario)]
    assert messages == [
        "entry 0: unknown carrier c9",
        "entry 0: terminal ogs1 is not a user terminal of the scenario",
        "entry 0: unknown node gw9",
    ]


def test_reference_violations_accept_a_valid_plan_and_index_entries(scenario: Scenario) -> None:
    assert reference_violations(_plan(_entry()), scenario=scenario) == []
    violations = reference_violations(_plan(_entry(), _entry("c9")), scenario=scenario)
    assert [(violation.rule, violation.entry_index) for violation in violations] == [(Rule.UNKNOWN_CARRIER, 1)]


def test_shared_steps() -> None:
    assert shared_steps([]).tolist() == []
    assert shared_steps([np.array([0, 1, 2]), np.array([2, 3]), np.array([3, 4])]).tolist() == [2, 3]


def test_terminal_overlap_violations_need_shared_steps() -> None:
    schedules = [_schedule("c1", "ut1", [0, 1, 2]), _schedule("c2", "ut1", [2, 3]), _schedule("c2", "ut2", [0, 1])]
    violations = terminal_overlap_violations(schedules)
    assert len(violations) == 1
    violation = violations[0]
    assert (violation.rule, violation.element, violation.first_step, violation.step_count) == (
        Rule.TERMINAL_CARRIER_OVERLAP,
        "ut1",
        2,
        1,
    )
    assert violation.message == "terminal ut1 is on more than one carrier (c1, c2) at 1 steps"
    assert terminal_overlap_violations([_schedule("c1", "ut1", [0]), _schedule("c1", "ut1", [1])]) == []
