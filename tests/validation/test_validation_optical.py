from typing import Any

import numpy as np
import pytest

from e2eps.plan.adaptor import EntrySchedule, PathTopology, TerminalSchedule
from e2eps.plan.models import InterferenceMode
from e2eps.scenario.models import Scenario
from e2eps.validation.optical import (
    _is_optical,
    _terminal_count,
    capacity_violations,
    optical_link_demand_bps,
    optical_peer_masks,
    optical_violations,
    terminal_count_violations,
)
from e2eps.validation.violations import Rule, Tier

STEPS = 3


def _path(*nodes: str, rank: int = 0) -> PathTopology:
    hops = len(nodes) - 1
    return PathTopology(
        beam_id="b1",
        rank=rank,
        nodes=nodes,
        tx_power_w=np.ones(hops),
        tx_delta_db=np.full(hops, np.nan),
        rx_delta_db=np.full(hops, np.nan),
    )


def _schedule(*terminals: tuple[str, float, tuple[PathTopology, ...]], steps: list[int]) -> EntrySchedule:
    return EntrySchedule(
        carrier_id="c1",
        entry_index=0,
        steps=np.array(steps),
        terminals=tuple(TerminalSchedule(terminal_id=t, share=0.5, demand_bps=d, paths=p) for t, d, p in terminals),
        interference_mode=InterferenceMode.DELTA_ONLY,
    )


@pytest.fixture
def schedules() -> list[EntrySchedule]:
    """ut1 (6 Gbit/s) over ogs1 -> sat1 -> sat2 at steps 0-1, with an RF backup; ut2 (6 Gbit/s) over ogs1 -> sat1 at 1-2,
    with a backup through sat2 -> sat1 that is not a primary link."""
    first = _schedule(
        ("ut1", 6e9, (_path("ogs1", "sat1", "sat2", "ut1"), _path("gw1", "sat2", "ut1", rank=1))),
        steps=[0, 1],
    )
    second = _schedule(
        ("ut2", 6e9, (_path("ogs1", "sat1", "ut2"), _path("ogs1", "sat2", "sat1", "ut2", rank=1))),
        steps=[1, 2],
    )
    return [first, second]


def _one_terminal(raw_scenario: dict[str, Any], node_index: int) -> Scenario:
    node = raw_scenario["nodes"][node_index]
    raw_scenario["nodes"][node_index] = node | {"optical_terminal": node["optical_terminal"] | {"count": 1}}
    return Scenario.model_validate(raw_scenario)


def test_is_optical_by_link_technology(scenario: Scenario) -> None:
    assert _is_optical("sat1", "sat2", scenario=scenario)
    assert not _is_optical("gw1", "sat1", scenario=scenario)


def test_optical_peer_masks_count_both_directions_of_primary_links(scenario: Scenario, schedules: list[EntrySchedule]) -> None:
    masks = optical_peer_masks(schedules, scenario=scenario, step_count=STEPS)

    assert set(masks) == {"ogs1", "sat1", "sat2"}
    assert masks["sat1"]["ogs1"].tolist() == [True, True, True]
    assert masks["sat1"]["sat2"].tolist() == [True, True, False]
    assert set(masks["sat2"]) == {"sat1"}


def test_optical_link_demand_counts_each_terminal_once_per_link(scenario: Scenario, schedules: list[EntrySchedule]) -> None:
    demand = optical_link_demand_bps(schedules, scenario=scenario, step_count=STEPS)

    assert list(demand) == [("ogs1", "sat1"), ("sat1", "sat2")]
    assert demand[("ogs1", "sat1")].tolist() == [6e9, 12e9, 6e9]
    assert demand[("sat1", "sat2")].tolist() == [6e9, 6e9, 0.0]


def test_terminal_count_of_an_optical_node(scenario: Scenario) -> None:
    assert _terminal_count(scenario.node("sat1")) == 4  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="gw1 has no optical terminal"):
        _terminal_count(scenario.node("gw1"))  # type: ignore[arg-type]


def test_terminal_count_violations_reject_too_many_peers(raw_scenario: dict[str, Any], schedules: list[EntrySchedule]) -> None:
    scenario = _one_terminal(raw_scenario, 4)
    peers = optical_peer_masks(schedules, scenario=scenario, step_count=STEPS)

    (violation,) = terminal_count_violations(peers, scenario=scenario)

    assert (violation.tier, violation.rule, violation.element) == (Tier.GEOMETRY, Rule.OPTICAL_TERMINAL_COUNT, "sat1")
    assert (violation.first_step, violation.step_count, violation.measured, violation.limit) == (0, 2, 2.0, 1.0)
    assert violation.message == "sat1 links to up to 2 optical peers with 1 terminals at 2 steps from step 0"


def test_terminal_count_violations_reject_a_user_terminal_peer(scenario: Scenario) -> None:
    with pytest.raises(ValueError, match="ut1 cannot hold an optical link"):
        terminal_count_violations({"ut1": {"sat1": np.ones(STEPS, dtype=bool)}}, scenario=scenario)


def test_capacity_violations_flag_links_routed_over_their_data_rate(scenario: Scenario) -> None:
    demand = {("ogs1", "sat1"): np.array([6e9, 12e9, 6e9]), ("sat1", "sat2"): np.array([6e9, 6e9, 0.0])}

    (violation,) = capacity_violations(demand, scenario=scenario)

    assert (violation.tier, violation.rule, violation.element) == (Tier.BUDGET, Rule.OPTICAL_CAPACITY, "ogs1->sat1")
    assert (violation.first_step, violation.step_count, violation.measured, violation.limit) == (1, 1, 12e9, 10e9)
    assert violation.message == "optical link ogs1->sat1 is routed up to 12.00 Gbit/s against 10.00 Gbit/s at 1 steps from step 1"


def test_optical_violations_combine_both_tiers(raw_scenario: dict[str, Any], schedules: list[EntrySchedule]) -> None:
    violations = optical_violations(schedules, scenario=_one_terminal(raw_scenario, 4), step_count=STEPS)

    assert [violation.rule for violation in violations] == [Rule.OPTICAL_TERMINAL_COUNT, Rule.OPTICAL_CAPACITY]
