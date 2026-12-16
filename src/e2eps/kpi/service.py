"""Service KPIs of a group of terminal series: one terminal, one carrier's terminals or the whole run (ADR-E2EPS-029).

A group holds per-step arrays of shape (steps, members). Throughput statistics count unserved scheduled steps as 0;
delay, SINR, margin, MODCOD and capacity statistics use served steps only. Unscheduled steps are left out entirely.
"""

from collections.abc import Sequence
from dataclasses import dataclass, fields

import numpy as np
from numpy.typing import ArrayLike

from e2eps.evaluator.models import IntArray, TerminalPerformance
from e2eps.kpi.stats import (
    DEFAULT_PERCENTILES,
    jain_index,
    masked_mean,
    masked_percentiles,
    mean_abs_change,
    outage_stats,
    ratio,
    switch_count,
)
from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray

DEMAND_TOLERANCE = 1e-9
JITTER_PERCENTILES = (50.0, 99.0)


@dataclass(frozen=True, eq=False)
class ServiceGroup:
    """Per-step service of a group of terminals, shape (steps, members); ``bandwidth_hz`` has shape (members,)."""

    throughput_bps: FloatArray
    goodput_bps: FloatArray
    demand_bps: FloatArray
    capacity_bps: FloatArray
    delay_s: FloatArray
    sinr_db: FloatArray
    margin_db: FloatArray
    modcod_index: IntArray
    serving_path: IntArray
    available: BoolArray
    scheduled: BoolArray
    bandwidth_hz: FloatArray

    @property
    def served(self) -> BoolArray:
        return self.available & self.scheduled

    @property
    def member_count(self) -> int:
        return int(self.available.shape[1])

    def member(self, index: int) -> "ServiceGroup":
        """The group of one member, keeping the (steps, 1) shape."""
        return ServiceGroup(**{f.name: getattr(self, f.name)[..., index : index + 1] for f in fields(self)})


def service_group(
    performance: TerminalPerformance, *, demand_bps: ArrayLike, bandwidth_hz: float, scheduled: ArrayLike | None = None
) -> ServiceGroup:
    """Group the terminals of one carrier; ``scheduled`` (steps, terminals) defaults to every step."""
    shape = performance.available.shape
    return ServiceGroup(
        throughput_bps=performance.throughput_bps,
        goodput_bps=performance.goodput_bps,
        demand_bps=np.broadcast_to(np.asarray(demand_bps, dtype=np.float64), shape),
        capacity_bps=performance.capacity_bps,
        delay_s=performance.delay_s,
        sinr_db=performance.sinr_db,
        margin_db=performance.margin_db,
        modcod_index=performance.modcod_index,
        serving_path=performance.serving_path,
        available=performance.available,
        scheduled=np.ones(shape, dtype=np.bool_)
        if scheduled is None
        else np.broadcast_to(np.asarray(scheduled, dtype=np.bool_), shape),
        bandwidth_hz=np.full(shape[1], bandwidth_hz),
    )


def concat_groups(groups: Sequence[ServiceGroup]) -> ServiceGroup:
    """Join groups over the same steps into one group of all their members."""
    if not groups:
        raise ValueError("concat_groups needs at least one group")
    if len({group.available.shape[0] for group in groups}) != 1:
        raise ValueError("groups must cover the same steps")
    return ServiceGroup(**{f.name: np.concatenate([getattr(g, f.name) for g in groups], axis=-1) for f in fields(ServiceGroup)})


@dataclass(frozen=True, eq=False)
class ServiceKpis:
    """KPIs of a service group. Percentile arrays follow the requested ``q``; ``None`` marks a KPI not defined at
    this level (MODCOD fractions across different tables, airtime utilisation across carriers)."""

    available_fraction: float
    demand_met_fraction: float
    throughput_mean_bps: float
    throughput_percentiles_bps: FloatArray
    goodput_mean_bps: float
    delay_mean_s: float
    delay_percentiles_s: FloatArray
    jitter_s: float
    delay_change_mean_s: float
    capacity_mean_bps: float
    spectral_efficiency_bps_per_hz: float
    sinr_percentiles_db: FloatArray
    margin_percentiles_db: FloatArray
    modcod_fraction: FloatArray | None
    outage_count: int
    outage_mean_s: float
    outage_max_s: float
    mtbo_s: float
    path_switches: int
    backup_fraction: float
    delivered_bits: float
    unmet_bits: float
    demand_satisfaction: float
    loss_rate: float
    utilisation_mean: float | None
    utilisation_peak: float | None
    fairness_jain: float


def _served_throughput(group: ServiceGroup) -> FloatArray:
    return np.where(group.served, group.throughput_bps, 0.0)


def _demand_met(group: ServiceGroup) -> BoolArray:
    return _served_throughput(group) >= group.demand_bps * (1.0 - DEMAND_TOLERANCE)


def _modcod_fraction(group: ServiceGroup, *, modcod_count: int) -> FloatArray:
    """Share of served member-steps at each MODCOD index, shape (modcod_count,)."""
    counts = np.bincount(group.modcod_index[group.served], minlength=modcod_count)
    if counts.size > modcod_count:
        raise ValueError(f"MODCOD index {counts.size - 1} is outside a table of {modcod_count}")
    total = counts.sum()
    return counts / total if total else np.full(modcod_count, np.nan)


def _airtime_load(group: ServiceGroup) -> FloatArray:
    """Airtime the served members' demand needs at their capacity, summed over members, shape (steps,)."""
    usable = group.served & (group.capacity_bps > 0)
    return np.where(usable, group.demand_bps / np.where(usable, group.capacity_bps, 1.0), 0.0).sum(axis=-1)


def _member_satisfaction(group: ServiceGroup) -> FloatArray:
    """Served / demand volume per member with demand."""
    demand = np.where(group.scheduled, group.demand_bps, 0.0).sum(axis=0)
    served = _served_throughput(group).sum(axis=0)
    return served[demand > 0] / demand[demand > 0]


def service_kpis(
    group: ServiceGroup,
    *,
    step_s: float,
    q: Sequence[float] = DEFAULT_PERCENTILES,
    modcod_count: int | None = None,
    airtime: bool = True,
) -> ServiceKpis:
    """KPIs of a group. ``modcod_count`` enables MODCOD fractions; ``airtime`` enables utilisation (one carrier)."""
    served, scheduled = group.served, group.scheduled
    active = scheduled.any(axis=-1)
    any_served = served.any(axis=-1)
    throughput = _served_throughput(group)
    goodput = np.where(served, group.goodput_bps, 0.0)
    delay_p50, delay_p99 = masked_percentiles(group.delay_s.ravel(), valid=served.ravel(), q=JITTER_PERCENTILES)
    outages = outage_stats(available=any_served, scheduled=active, step_s=step_s)
    throughput_volume = float(throughput.sum()) * step_s
    delivered = float(goodput.sum()) * step_s
    demand_volume = float(np.where(scheduled, group.demand_bps, 0.0).sum()) * step_s
    load = _airtime_load(group)
    return ServiceKpis(
        available_fraction=ratio(float(served.sum()), float(scheduled.sum())),
        demand_met_fraction=ratio(float((_demand_met(group) & scheduled).sum()), float(scheduled.sum())),
        throughput_mean_bps=masked_mean(throughput.sum(axis=-1), valid=active),
        throughput_percentiles_bps=masked_percentiles(throughput.sum(axis=-1), valid=active, q=q),
        goodput_mean_bps=masked_mean(goodput.sum(axis=-1), valid=active),
        delay_mean_s=masked_mean(group.delay_s, valid=served),
        delay_percentiles_s=masked_percentiles(group.delay_s.ravel(), valid=served.ravel(), q=q),
        jitter_s=float(delay_p99 - delay_p50),
        delay_change_mean_s=mean_abs_change(group.delay_s, valid=served),
        capacity_mean_bps=masked_mean(group.capacity_bps, valid=served),
        spectral_efficiency_bps_per_hz=masked_mean(group.capacity_bps / group.bandwidth_hz, valid=served),
        sinr_percentiles_db=masked_percentiles(group.sinr_db.ravel(), valid=served.ravel(), q=q),
        margin_percentiles_db=masked_percentiles(group.margin_db.ravel(), valid=served.ravel(), q=q),
        modcod_fraction=None if modcod_count is None else _modcod_fraction(group, modcod_count=modcod_count),
        outage_count=outages.events,
        outage_mean_s=outages.mean_s,
        outage_max_s=outages.max_s,
        mtbo_s=outages.mtbo_s,
        path_switches=sum(
            switch_count(group.serving_path[:, member], served=served[:, member]) for member in range(group.member_count)
        ),
        backup_fraction=masked_mean(group.serving_path > 0, valid=served),
        delivered_bits=delivered,
        unmet_bits=float(np.where(scheduled, np.maximum(group.demand_bps - throughput, 0.0), 0.0).sum()) * step_s,
        demand_satisfaction=ratio(throughput_volume, demand_volume),
        loss_rate=1.0 - ratio(delivered, throughput_volume),
        utilisation_mean=masked_mean(load, valid=any_served) if airtime else None,
        utilisation_peak=(float(load[any_served].max()) if any_served.any() else float("nan")) if airtime else None,
        fairness_jain=jain_index(_member_satisfaction(group)),
    )
