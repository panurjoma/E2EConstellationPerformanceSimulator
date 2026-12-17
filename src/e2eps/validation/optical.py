"""Optical links of the plan's primary paths (ADR-E2EPS-039).

- Tier 1 (rejects): a node cannot point lasers at more peers at once than its optical terminal ``count``. A link
  carried in both directions between two nodes uses one terminal at each end.
- Tier 2 (flags): the demand routed over an optical link (one direction) above its data rate. The evaluator then
  shares the link among the terminals crossing it, so the plan still runs.
"""

from collections.abc import Sequence

import numpy as np

from e2eps.plan.adaptor import EntrySchedule
from e2eps.scenario.adaptor import hop_link, optical_capacity_bps
from e2eps.scenario.models import Gateway, LinkTechnology, Satellite, Scenario
from e2eps.validation.geometry import primary_links
from e2eps.validation.violations import Rule, Tier, Violation, failing_steps
from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray


def _is_optical(tx: str, rx: str, *, scenario: Scenario) -> bool:
    return hop_link(scenario.node(tx), scenario.node(rx)).technology is LinkTechnology.OPTICAL


def optical_peer_masks(
    schedules: Sequence[EntrySchedule], *, scenario: Scenario, step_count: int
) -> dict[str, dict[str, BoolArray]]:
    """Steps at which each node holds an optical link with each peer on a primary path, either direction."""
    masks: dict[str, dict[str, BoolArray]] = {}
    for schedule in schedules:
        for tx, rx in primary_links(schedule):
            if not _is_optical(tx, rx, scenario=scenario):
                continue
            for node, peer in ((tx, rx), (rx, tx)):
                masks.setdefault(node, {}).setdefault(peer, np.zeros(step_count, dtype=np.bool_))[schedule.steps] = True
    return masks


def optical_link_demand_bps(
    schedules: Sequence[EntrySchedule], *, scenario: Scenario, step_count: int
) -> dict[tuple[str, str], FloatArray]:
    """Demand routed over each (transmitter, receiver) optical link by the primary paths, each terminal counted once."""
    demand: dict[tuple[str, str], FloatArray] = {}
    for schedule in schedules:
        for terminal in schedule.terminals:
            links = {
                hop
                for path in terminal.paths
                if path.rank == 0
                for hop in zip(path.nodes[:-1], path.nodes[1:], strict=True)
                if _is_optical(*hop, scenario=scenario)
            }
            for link in links:
                demand.setdefault(link, np.zeros(step_count))[schedule.steps] += terminal.demand_bps
    return dict(sorted(demand.items()))


def _terminal_count(node: Satellite | Gateway) -> int:
    if node.optical_terminal is None:
        raise ValueError(f"node {node.id} has no optical terminal")
    return node.optical_terminal.count


def terminal_count_violations(peers: dict[str, dict[str, BoolArray]], *, scenario: Scenario) -> list[Violation]:
    """Tier 1: one violation per node linked to more optical peers at once than it has terminals."""
    violations = []
    for node_id, masks in sorted(peers.items()):
        node = scenario.node(node_id)
        if not isinstance(node, Satellite | Gateway):
            raise ValueError(f"node {node_id} cannot hold an optical link")
        count = _terminal_count(node)
        used = np.sum(list(masks.values()), axis=0)
        summary = failing_steps(used > count, steps=np.arange(used.size))
        if summary is None:
            continue
        peak = int(used.max())
        violations.append(
            Violation(
                tier=Tier.GEOMETRY,
                rule=Rule.OPTICAL_TERMINAL_COUNT,
                element=node_id,
                first_step=summary[0],
                step_count=summary[1],
                measured=float(peak),
                limit=float(count),
                message=(
                    f"{node_id} links to up to {peak} optical peers with {count} terminals "
                    f"at {summary[1]} steps from step {summary[0]}"
                ),
            )
        )
    return violations


def capacity_violations(demand: dict[tuple[str, str], FloatArray], *, scenario: Scenario) -> list[Violation]:
    """Tier 2: one violation per optical link whose routed demand exceeds its data rate at some step."""
    violations = []
    for (tx, rx), routed in demand.items():
        capacity = optical_capacity_bps(hop_link(scenario.node(tx), scenario.node(rx)))
        summary = failing_steps(routed > capacity, steps=np.arange(routed.size))
        if summary is None:
            continue
        peak = float(routed.max())
        violations.append(
            Violation(
                tier=Tier.BUDGET,
                rule=Rule.OPTICAL_CAPACITY,
                element=f"{tx}->{rx}",
                first_step=summary[0],
                step_count=summary[1],
                measured=peak,
                limit=capacity,
                message=(
                    f"optical link {tx}->{rx} is routed up to {peak / 1e9:.2f} Gbit/s against {capacity / 1e9:.2f} Gbit/s "
                    f"at {summary[1]} steps from step {summary[0]}"
                ),
            )
        )
    return violations


def optical_violations(schedules: Sequence[EntrySchedule], *, scenario: Scenario, step_count: int) -> list[Violation]:
    """Terminal count (tier 1) and link capacity (tier 2) violations of the plan's primary paths."""
    peers = optical_peer_masks(schedules, scenario=scenario, step_count=step_count)
    demand = optical_link_demand_bps(schedules, scenario=scenario, step_count=step_count)
    return terminal_count_violations(peers, scenario=scenario) + capacity_violations(demand, scenario=scenario)
