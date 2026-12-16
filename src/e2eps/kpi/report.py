"""Thin pydantic edge of the KPI aggregation: per-terminal, per-carrier and run records (ADR-E2EPS-029)."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, fields
from typing import Any

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from e2eps.kpi.asset import usage_stats
from e2eps.kpi.service import ServiceGroup, ServiceKpis, concat_groups, service_kpis
from e2eps.kpi.stats import DEFAULT_PERCENTILES
from e2eps.kpi.usage import AssetKey, Direction, Resource, UsageSeries
from e2eps.validation.violations import ValidationReport

_PERCENTILE_FIELDS = (
    "throughput_percentiles_bps",
    "delay_percentiles_s",
    "sinr_percentiles_db",
    "margin_percentiles_db",
)


_MODEL_CONFIG = ConfigDict(frozen=True, extra="forbid", ser_json_inf_nan="constants")


class KpiRecord(BaseModel):
    """Service KPIs of a terminal, a carrier or the run; percentiles are keyed ``p<q>`` (for example ``p95``).

    Undefined statistics are NaN and an outage-free MTBO is ``inf``; JSON writes them as the ``NaN`` and ``Infinity`` constants.
    """

    model_config = _MODEL_CONFIG

    available_fraction: float
    demand_met_fraction: float
    throughput_mean_bps: float
    throughput_percentiles_bps: dict[str, float]
    goodput_mean_bps: float
    delay_mean_s: float
    delay_percentiles_s: dict[str, float]
    jitter_s: float
    delay_change_mean_s: float
    capacity_mean_bps: float
    spectral_efficiency_bps_per_hz: float
    sinr_percentiles_db: dict[str, float]
    margin_percentiles_db: dict[str, float]
    modcod_fraction: tuple[float, ...] | None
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
    fairness_jain: float | None


class TerminalKpiRecord(KpiRecord):
    carrier_id: str
    terminal_id: str


class CarrierKpiRecord(KpiRecord):
    carrier_id: str


class AssetUsageRecord(BaseModel):
    """Use of one resource (power W, bandwidth Hz, optical throughput bit/s) in one direction, for an interface, a node
    (``port`` None) or all nodes of a kind (``node_id`` and ``port`` None). Pooled levels use the ratio of sums; the
    over-capacity fraction is the share of steps any pooled interface exceeds its capacity (power-limited time for
    transmit power). NaN where the capacity is unknown (ADR-E2EPS-030)."""

    model_config = _MODEL_CONFIG

    node_kind: str
    node_id: str | None
    port: str | None
    direction: Direction
    resource: Resource
    capacity: float
    used_mean: float
    used_peak: float
    used_p95: float
    utilisation_mean: float
    utilisation_peak: float
    utilisation_p95: float
    over_capacity_fraction: float


class AssetReport(BaseModel):
    model_config = _MODEL_CONFIG

    interfaces: tuple[AssetUsageRecord, ...]
    nodes: tuple[AssetUsageRecord, ...]
    fleet: tuple[AssetUsageRecord, ...]


class KpiReport(BaseModel):
    model_config = _MODEL_CONFIG

    percentiles: tuple[float, ...] = Field(min_length=1)
    run: KpiRecord
    carriers: tuple[CarrierKpiRecord, ...]
    terminals: tuple[TerminalKpiRecord, ...]
    assets: AssetReport | None = None
    validation: ValidationReport | None = None


@dataclass(frozen=True, eq=False)
class CarrierSeries:
    """Run-length service of one carrier: its terminal IDs (in member order), group and MODCOD table size."""

    carrier_id: str
    terminal_ids: tuple[str, ...]
    group: ServiceGroup
    modcod_count: int


def percentile_key(q: float) -> str:
    return f"p{q:g}"


def record_fields(kpis: ServiceKpis, *, q: Sequence[float]) -> dict[str, Any]:
    """Plain values of ``kpis``: percentile arrays as ``p<q>`` dicts and MODCOD fractions as a tuple."""
    values: dict[str, Any] = {f.name: getattr(kpis, f.name) for f in fields(kpis)}
    for name in _PERCENTILE_FIELDS:
        values[name] = {percentile_key(level): float(value) for level, value in zip(q, values[name], strict=True)}
    if kpis.modcod_fraction is not None:
        values["modcod_fraction"] = tuple(float(value) for value in np.asarray(kpis.modcod_fraction))
    return values


def _asset_record(series: Sequence[UsageSeries], *, node_id: str | None, port: str | None) -> AssetUsageRecord:
    key = series[0].key
    stats = usage_stats(np.column_stack([item.used for item in series]), capacity=np.array([item.capacity for item in series]))
    return AssetUsageRecord(
        node_kind=key.node_kind, node_id=node_id, port=port, direction=key.direction, resource=key.resource, **stats._asdict()
    )


def _pooled(
    series: Sequence[UsageSeries], *, level: Callable[[AssetKey], tuple[Any, ...]]
) -> dict[tuple[Any, ...], list[UsageSeries]]:
    groups: dict[tuple[Any, ...], list[UsageSeries]] = {}
    for item in series:
        groups.setdefault(level(item.key), []).append(item)
    return groups


def asset_report(series: Sequence[UsageSeries]) -> AssetReport:
    """Asset utilisation per interface, per node (its interfaces pooled) and per node kind (all its nodes pooled)."""
    nodes = _pooled(series, level=lambda key: (key.node_kind, key.node_id, key.direction, key.resource))
    fleet = _pooled(series, level=lambda key: (key.node_kind, key.direction, key.resource))
    return AssetReport(
        interfaces=tuple(_asset_record([item], node_id=item.key.node_id, port=item.key.port) for item in series),
        nodes=tuple(_asset_record(group, node_id=group[0].key.node_id, port=None) for group in nodes.values()),
        fleet=tuple(_asset_record(group, node_id=None, port=None) for group in fleet.values()),
    )


def kpi_report(
    carriers: Sequence[CarrierSeries],
    *,
    step_s: float,
    q: Sequence[float] = DEFAULT_PERCENTILES,
    assets: Sequence[UsageSeries] | None = None,
    validation: ValidationReport | None = None,
) -> KpiReport:
    """KPIs per terminal, per carrier and for the run, plus asset utilisation when ``assets`` is given and the
    Constraint Validator report when ``validation`` is. Run-level MODCOD fractions and airtime utilisation are not
    defined (tables and carriers differ), and terminal-level fairness is trivial, so they are ``None``."""
    if not carriers:
        raise ValueError("kpi_report needs at least one carrier")
    terminals: list[TerminalKpiRecord] = []
    carrier_records: list[CarrierKpiRecord] = []
    for carrier in carriers:
        if len(carrier.terminal_ids) != carrier.group.member_count:
            raise ValueError(f"carrier {carrier.carrier_id} needs one terminal ID per member")
        for index, terminal_id in enumerate(carrier.terminal_ids):
            kpis = service_kpis(carrier.group.member(index), step_s=step_s, q=q, modcod_count=carrier.modcod_count)
            values = {**record_fields(kpis, q=q), "fairness_jain": None}
            terminals.append(TerminalKpiRecord(carrier_id=carrier.carrier_id, terminal_id=terminal_id, **values))
        kpis = service_kpis(carrier.group, step_s=step_s, q=q, modcod_count=carrier.modcod_count)
        carrier_records.append(CarrierKpiRecord(carrier_id=carrier.carrier_id, **record_fields(kpis, q=q)))
    run = service_kpis(concat_groups([carrier.group for carrier in carriers]), step_s=step_s, q=q, airtime=False)
    return KpiReport(
        percentiles=tuple(q),
        run=KpiRecord(**record_fields(run, q=q)),
        carriers=tuple(carrier_records),
        terminals=tuple(terminals),
        assets=asset_report(assets) if assets else None,
        validation=validation,
    )
