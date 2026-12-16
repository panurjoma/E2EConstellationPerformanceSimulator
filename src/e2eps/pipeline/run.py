"""End-to-end entry point: plan, scenario and time base in; per-step carrier results, asset usage and KPIs out
(ADR-E2EPS-031).

Pipeline: schedule the plan onto steps, sum the RF power of every transmitting antenna, build each path's radio state
from node positions, evaluate paths, carriers and terminals per entry, assemble run-length series per carrier and
aggregate KPIs. Positions come from a ``PositionProvider``; the in-process Keplerian provider is the default.
"""

import logging
from collections.abc import Sequence
from dataclasses import dataclass

from e2eps.evaluator.carrier import evaluate_carrier, evaluate_terminals
from e2eps.evaluator.models import IntArray, TerminalPerformance
from e2eps.evaluator.path import evaluate_path
from e2eps.kpi.report import CarrierSeries, KpiReport, kpi_report
from e2eps.kpi.service import service_group
from e2eps.kpi.stats import DEFAULT_PERCENTILES
from e2eps.kpi.usage import UsageSeries, asset_usage
from e2eps.network.state import InterfaceKey, build_entry_inputs, rf_power_w
from e2eps.pipeline.assembly import EntryBlock, member_ids, run_demand, run_entry_index, run_performance, run_scheduled
from e2eps.plan.adaptor import EntrySchedule, schedule_plan, step_offsets_s
from e2eps.plan.models import Plan, TimeBase
from e2eps.position.provider import PositionProvider, keplerian_provider
from e2eps.scenario.adaptor import link_settings
from e2eps.scenario.models import Scenario, UserTerminal
from e2eps_perf.diagnostics import reason_counts
from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class CarrierRun:
    """Per-step results of one carrier over the run, shape (steps, members) unless noted.

    ``terminal_ids`` lists every terminal the carrier serves in any entry (column order). ``entry_index`` (steps,) is the
    active plan entry, -1 when idle. Unscheduled terminal-steps have reason ``NOT_SCHEDULED`` and fill values.
    """

    carrier_id: str
    terminal_ids: tuple[str, ...]
    entry_index: IntArray
    scheduled: BoolArray
    demand_bps: FloatArray
    performance: TerminalPerformance

    def reason_counts(self) -> dict[str, int]:
        """Reason codes over the scheduled terminal-steps."""
        return reason_counts(self.performance.reason[self.scheduled])


@dataclass(frozen=True, eq=False)
class SimulationResult:
    """Outputs of one run: step offsets from the epoch (steps,), carriers in plan order, asset usage and KPIs."""

    time_base: TimeBase
    offsets_s: FloatArray
    carriers: tuple[CarrierRun, ...]
    assets: tuple[UsageSeries, ...]
    kpis: KpiReport


def reference_errors(plan: Plan, *, scenario: Scenario) -> list[str]:
    """Plan references missing from the scenario: carriers, path nodes and terminals that are not user terminals."""
    nodes = {node.id: node for node in scenario.nodes}
    carriers = {carrier.id for carrier in scenario.carriers}
    errors: list[str] = []
    for index, entry in enumerate(plan.entries):
        if entry.carrier_id not in carriers:
            errors.append(f"entry {index}: unknown carrier {entry.carrier_id}")
        for terminal in entry.terminals:
            if not isinstance(nodes.get(terminal.terminal_id), UserTerminal):
                errors.append(f"entry {index}: terminal {terminal.terminal_id} is not a user terminal of the scenario")
        unknown = sorted({node for path in entry.paths() for node in path.nodes if node not in nodes})
        if unknown:
            errors.append(f"entry {index}: unknown nodes {', '.join(unknown)}")
    return errors


def check_references(plan: Plan, *, scenario: Scenario) -> None:
    errors = reference_errors(plan, scenario=scenario)
    if errors:
        raise ValueError(f"plan {plan.plan_id} does not match scenario {scenario.scenario_id}: " + "; ".join(errors))


def evaluate_entry(
    schedule: EntrySchedule,
    *,
    scenario: Scenario,
    provider: PositionProvider,
    offsets_s: FloatArray,
    rf_power: dict[InterfaceKey, FloatArray],
) -> TerminalPerformance:
    """Evaluate every path, then each terminal's carrier and the airtime sharing, over the entry's steps."""
    settings = link_settings(schedule.carrier_id, scenario=scenario)
    inputs = build_entry_inputs(schedule, scenario=scenario, provider=provider, offsets_s=offsets_s, rf_power=rf_power)
    links = [evaluate_carrier([evaluate_path(path, settings=settings) for path in terminal]) for terminal in inputs]
    return evaluate_terminals(links, share=schedule.share, demand_bps=schedule.demand_bps, packet_bits=settings.packet_bits)


def carrier_runs(
    schedules: Sequence[EntrySchedule], *, performances: Sequence[TerminalPerformance], step_count: int
) -> tuple[CarrierRun, ...]:
    """Run-length results per carrier, in order of first appearance in the plan."""
    blocks: dict[str, list[EntryBlock]] = {}
    for schedule, performance in zip(schedules, performances, strict=True):
        blocks.setdefault(schedule.carrier_id, []).append(
            EntryBlock(
                entry_index=schedule.entry_index,
                steps=schedule.steps,
                terminal_ids=tuple(terminal.terminal_id for terminal in schedule.terminals),
                performance=performance,
                demand_bps=schedule.demand_bps,
            )
        )
    runs = []
    for carrier_id, carrier_blocks in blocks.items():
        members = member_ids(carrier_blocks)
        runs.append(
            CarrierRun(
                carrier_id=carrier_id,
                terminal_ids=members,
                entry_index=run_entry_index(carrier_blocks, step_count=step_count),
                scheduled=run_scheduled(carrier_blocks, members=members, step_count=step_count),
                demand_bps=run_demand(carrier_blocks, members=members, step_count=step_count),
                performance=run_performance(carrier_blocks, members=members, step_count=step_count),
            )
        )
    return tuple(runs)


def carrier_series(run: CarrierRun, *, scenario: Scenario) -> CarrierSeries:
    """KPI input of a carrier run: its service group, bandwidth and MODCOD table size."""
    carrier = scenario.carrier(run.carrier_id)
    group = service_group(run.performance, demand_bps=run.demand_bps, bandwidth_hz=carrier.bandwidth_hz, scheduled=run.scheduled)
    modcod_count = len(scenario.modcod_table(carrier.modcod_table_id).required_sinr_db)
    return CarrierSeries(carrier_id=run.carrier_id, terminal_ids=run.terminal_ids, group=group, modcod_count=modcod_count)


def run_simulation(
    plan: Plan,
    scenario: Scenario,
    time_base: TimeBase,
    *,
    position_provider: PositionProvider | None = None,
    percentiles: Sequence[float] = DEFAULT_PERCENTILES,
) -> SimulationResult:
    """Evaluate ``plan`` on ``scenario`` over ``time_base``. Raises ``ValueError`` when the plan references what the
    scenario lacks, or when no plan entry has a step inside the run window."""
    check_references(plan, scenario=scenario)
    offsets = step_offsets_s(window_s=time_base.window_s, step_s=time_base.step_s)
    schedules = schedule_plan(plan, time_base=time_base)
    if not schedules:
        raise ValueError(f"plan {plan.plan_id} has no entry inside the run window")
    provider = position_provider or keplerian_provider(scenario, epoch_utc=time_base.epoch_utc)
    rf_power = rf_power_w(schedules, scenario=scenario, step_count=offsets.size)
    performances = [
        evaluate_entry(schedule, scenario=scenario, provider=provider, offsets_s=offsets, rf_power=rf_power)
        for schedule in schedules
    ]
    carriers = carrier_runs(schedules, performances=performances, step_count=offsets.size)
    assets = tuple(asset_usage(schedules, performances=performances, scenario=scenario, step_count=offsets.size))
    kpis = kpi_report(
        [carrier_series(run, scenario=scenario) for run in carriers], step_s=time_base.step_s, q=percentiles, assets=assets
    )
    LOGGER.info(
        "plan %s on scenario %s: %d steps, %d carriers, availability %.4f",
        plan.plan_id,
        scenario.scenario_id,
        offsets.size,
        len(carriers),
        kpis.run.available_fraction,
    )
    return SimulationResult(time_base=time_base, offsets_s=offsets, carriers=carriers, assets=assets, kpis=kpis)
