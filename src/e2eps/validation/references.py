"""Tier 0: plan references against the scenario catalogue, and one carrier per user terminal at a time
(ADR-E2EPS-014, 022, 033)."""

from collections.abc import Sequence
from itertools import pairwise

import numpy as np

from e2eps.evaluator.models import IntArray
from e2eps.plan.adaptor import EntrySchedule
from e2eps.plan.models import Plan, PlanEntry
from e2eps.scenario.adaptor import hop_link
from e2eps.scenario.models import Scenario, UserTerminal
from e2eps.validation.violations import Rule, Tier, Violation, failing_steps


def _violation(rule: Rule, *, element: str, entry_index: int, message: str) -> Violation:
    return Violation(tier=Tier.REFERENCES, rule=rule, element=element, entry_index=entry_index, message=message)


def _hop_violations(entry: PlanEntry, *, entry_index: int, scenario: Scenario) -> list[Violation]:
    """Hops between known nodes that no interface pair can carry (ground to ground, or a missing interface)."""
    known = {node.id for node in scenario.nodes}
    links = dict.fromkeys(link for path in entry.paths() for link in pairwise(path.nodes) if set(link) <= known)
    violations = []
    for tx, rx in links:
        try:
            hop_link(scenario.node(tx), scenario.node(rx))
        except ValueError as error:
            violations.append(
                _violation(
                    Rule.HOP_INTERFACE, element=f"{tx}->{rx}", entry_index=entry_index, message=f"entry {entry_index}: {error}"
                )
            )
    return violations


def entry_reference_violations(entry: PlanEntry, *, entry_index: int, scenario: Scenario) -> list[Violation]:
    nodes = {node.id: node for node in scenario.nodes}
    violations = []
    if entry.carrier_id not in {carrier.id for carrier in scenario.carriers}:
        message = f"entry {entry_index}: unknown carrier {entry.carrier_id}"
        violations.append(_violation(Rule.UNKNOWN_CARRIER, element=entry.carrier_id, entry_index=entry_index, message=message))
    for terminal in entry.terminals:
        if not isinstance(nodes.get(terminal.terminal_id), UserTerminal):
            message = f"entry {entry_index}: terminal {terminal.terminal_id} is not a user terminal of the scenario"
            violations.append(
                _violation(Rule.NOT_USER_TERMINAL, element=terminal.terminal_id, entry_index=entry_index, message=message)
            )
    for node in sorted({node for path in entry.paths() for node in path.nodes if node not in nodes}):
        message = f"entry {entry_index}: unknown node {node}"
        violations.append(_violation(Rule.UNKNOWN_NODE, element=node, entry_index=entry_index, message=message))
    return violations + _hop_violations(entry, entry_index=entry_index, scenario=scenario)


def reference_violations(plan: Plan, *, scenario: Scenario) -> list[Violation]:
    """Every entry's unknown carrier, unknown path nodes, terminals that are not user terminals and unsupported hops."""
    return [
        violation
        for index, entry in enumerate(plan.entries)
        for violation in entry_reference_violations(entry, entry_index=index, scenario=scenario)
    ]


def shared_steps(step_sets: Sequence[IntArray]) -> IntArray:
    """Steps that appear in more than one of ``step_sets`` (each without repeats), sorted."""
    if not step_sets:
        return np.zeros(0, dtype=np.int64)
    values, counts = np.unique(np.concatenate(step_sets), return_counts=True)
    return values[counts > 1].astype(np.int64)


def terminal_overlap_violations(schedules: Sequence[EntrySchedule]) -> list[Violation]:
    """A user terminal on more than one carrier at the same step (ADR-E2EPS-022)."""
    entries: dict[str, list[EntrySchedule]] = {}
    for schedule in schedules:
        for terminal in schedule.terminals:
            entries.setdefault(terminal.terminal_id, []).append(schedule)
    violations = []
    for terminal_id, terminal_entries in entries.items():
        steps = shared_steps([schedule.steps for schedule in terminal_entries])
        summary = failing_steps(np.ones(steps.size, dtype=np.bool_), steps=steps)
        if summary is None:
            continue
        carriers = ", ".join(sorted({schedule.carrier_id for schedule in terminal_entries}))
        violations.append(
            Violation(
                tier=Tier.REFERENCES,
                rule=Rule.TERMINAL_CARRIER_OVERLAP,
                element=terminal_id,
                first_step=summary[0],
                step_count=summary[1],
                message=f"terminal {terminal_id} is on more than one carrier ({carriers}) at {summary[1]} steps",
            )
        )
    return violations
