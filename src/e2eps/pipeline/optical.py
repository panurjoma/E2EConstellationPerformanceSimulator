"""Share each optical link's data rate among the carriers crossing it (ADR-E2EPS-039).

Carriers are evaluated one entry at a time, so a path's optical cap only bounds that path. This adapter gathers, over
the whole run, the throughput every terminal's serving path carries over each optical link (one direction of a laser
link between two nodes) and cuts the terminals on an overloaded link by ``e2eps_perf.transport``. Throughput, goodput
and airtime fraction are scaled; capacity, delay and the reason code are kept.
"""

import dataclasses
from collections.abc import Sequence
from itertools import pairwise

import numpy as np

from e2eps.evaluator.models import TerminalPerformance
from e2eps.plan.adaptor import EntrySchedule
from e2eps.scenario.adaptor import hop_link, optical_capacity_bps
from e2eps.scenario.models import LinkTechnology, Scenario
from e2eps_perf.sinr import BoolArray
from e2eps_perf.transport import share_link_capacity
from e2eps_perf.units import FloatArray

OpticalLink = tuple[str, str]


def plan_optical_links(schedules: Sequence[EntrySchedule], *, scenario: Scenario) -> dict[OpticalLink, float]:
    """Capacity of every (transmitter, receiver) optical link on any path of the plan, in order of first appearance."""
    links: dict[OpticalLink, float] = {}
    for schedule in schedules:
        for terminal in schedule.terminals:
            for path in terminal.paths:
                for tx, rx in pairwise(path.nodes):
                    if (tx, rx) in links:
                        continue
                    link = hop_link(scenario.node(tx), scenario.node(rx))
                    if link.technology is LinkTechnology.OPTICAL:
                        links[(tx, rx)] = optical_capacity_bps(link)
    return links


def _flows(schedules: Sequence[EntrySchedule]) -> list[tuple[int, int]]:
    """(schedule, member) of every terminal of every entry, the flow axis of the run."""
    return [(position, member) for position, schedule in enumerate(schedules) for member in range(len(schedule.terminals))]


def serving_link_uses(
    schedules: Sequence[EntrySchedule],
    *,
    performances: Sequence[TerminalPerformance],
    links: Sequence[OpticalLink],
    step_count: int,
) -> BoolArray:
    """Whether each flow's serving path crosses each optical link at each run step, shape (steps, flows, links)."""
    column = {link: index for index, link in enumerate(links)}
    flows = _flows(schedules)
    uses = np.zeros((step_count, len(flows), len(links)), dtype=np.bool_)
    for flow, (position, member) in enumerate(flows):
        schedule = schedules[position]
        serving = performances[position].serving_path[:, member]
        for index, path in enumerate(schedule.terminals[member].paths):
            for hop in pairwise(path.nodes):
                if hop in column:
                    uses[schedule.steps, flow, column[hop]] |= serving == index
    return uses


def flow_throughput_bps(
    schedules: Sequence[EntrySchedule], *, performances: Sequence[TerminalPerformance], step_count: int
) -> FloatArray:
    """Throughput of every flow at each run step, shape (steps, flows); 0 outside its entry."""
    flows = _flows(schedules)
    rate = np.zeros((step_count, len(flows)))
    for flow, (position, member) in enumerate(flows):
        rate[schedules[position].steps, flow] = performances[position].throughput_bps[:, member]
    return rate


def scale_terminals(performance: TerminalPerformance, *, scale: FloatArray) -> TerminalPerformance:
    """Cut throughput, goodput and airtime by ``scale`` (steps, terminals); the rest is unchanged."""
    return dataclasses.replace(
        performance,
        throughput_bps=performance.throughput_bps * scale,
        goodput_bps=performance.goodput_bps * scale,
        airtime_fraction=performance.airtime_fraction * scale,
    )


def share_optical_capacity(
    schedules: Sequence[EntrySchedule],
    *,
    performances: Sequence[TerminalPerformance],
    scenario: Scenario,
    step_count: int,
) -> list[TerminalPerformance]:
    """Evaluator outputs with every optical link held within its data rate; unchanged when no link is overloaded."""
    links = plan_optical_links(schedules, scenario=scenario)
    if not links:
        return list(performances)
    uses = serving_link_uses(schedules, performances=performances, links=list(links), step_count=step_count)
    rate = flow_throughput_bps(schedules, performances=performances, step_count=step_count)
    scale = share_link_capacity(rate, uses=uses, capacity_bps=np.array(list(links.values())))
    flows = _flows(schedules)
    result = []
    for position, (schedule, performance) in enumerate(zip(schedules, performances, strict=True)):
        columns = [flow for flow, (owner, _) in enumerate(flows) if owner == position]
        result.append(scale_terminals(performance, scale=scale[np.ix_(schedule.steps, np.array(columns, dtype=np.int64))]))
    return result
