"""Tier 1: geometry of every hop of every primary path at its scheduled steps (ADR-E2EPS-014, 033).

Rules: line of sight; elevation of the ground end at or above its ``min_elevation_deg``; off-axis angle within
``max_scan_deg`` at each phased-array end of an RF hop. They are the geometric conditions of the Network State Builder,
so a plan that passes has no hop down for geometric reasons on its primary paths. Backups are not checked: they exist
to cover a failed primary.
"""

from collections.abc import Sequence
from itertools import pairwise

import numpy as np

from e2eps.evaluator.models import IntArray
from e2eps.network.state import geometry_up, hop_min_elevation_rad, scan_reachable
from e2eps.plan.adaptor import EntrySchedule
from e2eps.position.hops import HopGeometry, path_geometry
from e2eps.position.provider import PositionProvider
from e2eps.scenario.adaptor import hop_link
from e2eps.scenario.models import RfAntenna, Scenario
from e2eps.validation.violations import Rule, Tier, Violation, failing_steps
from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray


def primary_links(schedule: EntrySchedule) -> tuple[tuple[str, str], ...]:
    """Distinct (transmitter, receiver) links of the entry's primary paths, in order of first appearance."""
    links = (
        link for terminal in schedule.terminals for path in terminal.paths if path.rank == 0 for link in pairwise(path.nodes)
    )
    return tuple(dict.fromkeys(links))


def _worst_deg(measured_rad: FloatArray, *, failing: BoolArray, largest: bool) -> float:
    values = measured_rad[failing]
    return float(np.rad2deg(values.max() if largest else values.min()))


def step_violation(
    rule: Rule,
    *,
    failing: BoolArray,
    steps: IntArray,
    element: str,
    entry_index: int,
    what: str,
    measured: float | None = None,
    limit: float | None = None,
) -> list[Violation]:
    """One tier 1 violation summarising the failing steps (none when nothing fails); angles in degrees."""
    summary = failing_steps(failing, steps=steps)
    if summary is None:
        return []
    detail = "" if measured is None else f" (worst {measured:.2f} deg, limit {limit:.2f} deg)"
    return [
        Violation(
            tier=Tier.GEOMETRY,
            rule=rule,
            element=element,
            entry_index=entry_index,
            first_step=summary[0],
            step_count=summary[1],
            measured=measured,
            limit=limit,
            message=f"entry {entry_index}: {element} {what} at {summary[1]} steps from step {summary[0]}{detail}",
        )
    ]


def link_geometry_violations(
    tx: str, rx: str, *, scenario: Scenario, geometry: HopGeometry, steps: IntArray, entry_index: int
) -> list[Violation]:
    """Violations of one link, from the geometry of its two-node path over the entry's steps."""
    tx_node, rx_node = scenario.node(tx), scenario.node(rx)
    element = f"{tx}->{rx}"
    line_of_sight = geometry.line_of_sight[:, 0]
    elevation = geometry.elevation_rad[:, 0]
    min_elevation = hop_min_elevation_rad(tx_node, rx_node)
    low = line_of_sight & ~geometry_up(elevation, line_of_sight=line_of_sight, min_elevation_rad=min_elevation)
    violations = step_violation(
        Rule.LINE_OF_SIGHT,
        failing=~line_of_sight,
        steps=steps,
        element=element,
        entry_index=entry_index,
        what="has no line of sight",
    )
    if low.any():
        violations += step_violation(
            Rule.MIN_ELEVATION,
            failing=low,
            steps=steps,
            element=element,
            entry_index=entry_index,
            what="is below the minimum elevation",
            measured=_worst_deg(elevation, failing=low, largest=False),
            limit=float(np.rad2deg(min_elevation)),
        )
    link = hop_link(tx_node, rx_node)
    if isinstance(link.tx_interface, RfAntenna) and isinstance(link.rx_interface, RfAntenna):
        ends = ((tx, link.tx_interface, geometry.tx_off_axis_rad[:, 0]), (rx, link.rx_interface, geometry.rx_off_axis_rad[:, 0]))
        for node, antenna, off_axis in ends:
            beyond = ~scan_reachable(antenna, off_axis_rad=off_axis)
            if beyond.any():
                violations += step_violation(
                    Rule.SCAN_LIMIT,
                    failing=beyond,
                    steps=steps,
                    element=f"{element} at {node}",
                    entry_index=entry_index,
                    what="exceeds the scan limit",
                    measured=_worst_deg(off_axis, failing=beyond, largest=True),
                    limit=antenna.max_scan_deg,
                )
    return violations


def geometry_violations(
    schedules: Sequence[EntrySchedule], *, scenario: Scenario, provider: PositionProvider, offsets_s: FloatArray
) -> list[Violation]:
    """Tier 1 violations of every primary link of every entry, over the entry's steps."""
    violations = []
    for schedule in schedules:
        offsets = offsets_s[schedule.steps]
        for tx, rx in primary_links(schedule):
            geometry = path_geometry(provider((tx, rx), offsets_s=offsets), grazing_altitude_m=scenario.isl_grazing_altitude_m)
            violations += link_geometry_violations(
                tx, rx, scenario=scenario, geometry=geometry, steps=schedule.steps, entry_index=schedule.entry_index
            )
    return violations
