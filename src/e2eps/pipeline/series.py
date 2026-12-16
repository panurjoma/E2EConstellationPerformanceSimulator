"""JSON-ready per-step series of a simulation result for plotting (issue #18).

Arrays become lists; NaN and infinities become ``None`` so the output is strict JSON. ``serving_path`` indexes the
terminal's scheduled paths (beams in plan order, then primary and backups), -1 when unserved; ``entry_index`` is the
active plan entry of the carrier, -1 when idle.
"""

import numpy as np
from numpy.typing import ArrayLike
from pydantic import BaseModel, ConfigDict

from e2eps.kpi.usage import UsageSeries
from e2eps.pipeline.run import CarrierRun, SimulationResult
from e2eps_perf.diagnostics import ReasonCode


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class TerminalStepSeries(_Frozen):
    terminal_id: str
    scheduled: list[bool]
    available: list[bool]
    reason: list[str]
    serving_path: list[int]
    modcod_index: list[int]
    demand_bps: list[float | None]
    throughput_bps: list[float | None]
    goodput_bps: list[float | None]
    sinr_db: list[float | None]
    margin_db: list[float | None]
    delay_s: list[float | None]


class CarrierStepSeries(_Frozen):
    carrier_id: str
    entry_index: list[int]
    throughput_bps: list[float | None]
    goodput_bps: list[float | None]
    terminals: list[TerminalStepSeries]


class AssetStepSeries(_Frozen):
    node_kind: str
    node_id: str
    port: str
    direction: str
    resource: str
    capacity: float | None
    used: list[float | None]


class RunSeries(_Frozen):
    offsets_s: list[float]
    carriers: list[CarrierStepSeries]
    assets: list[AssetStepSeries]


def finite_list(values: ArrayLike) -> list[float | None]:
    """Floats as a list, with ``None`` where a value is NaN or infinite."""
    array = np.asarray(values, dtype=np.float64)
    return [float(value) if np.isfinite(value) else None for value in array.ravel()]


def _int_list(values: ArrayLike) -> list[int]:
    return [int(value) for value in np.asarray(values).ravel()]


def _bool_list(values: ArrayLike) -> list[bool]:
    return [bool(value) for value in np.asarray(values).ravel()]


def terminal_step_series(run: CarrierRun, *, column: int) -> TerminalStepSeries:
    """Series of the terminal in ``column`` of a carrier run."""
    performance = run.performance
    return TerminalStepSeries(
        terminal_id=run.terminal_ids[column],
        scheduled=_bool_list(run.scheduled[:, column]),
        available=_bool_list(performance.available[:, column]),
        reason=[ReasonCode(code).name for code in _int_list(performance.reason[:, column])],
        serving_path=_int_list(performance.serving_path[:, column]),
        modcod_index=_int_list(performance.modcod_index[:, column]),
        demand_bps=finite_list(run.demand_bps[:, column]),
        throughput_bps=finite_list(performance.throughput_bps[:, column]),
        goodput_bps=finite_list(performance.goodput_bps[:, column]),
        sinr_db=finite_list(performance.sinr_db[:, column]),
        margin_db=finite_list(performance.margin_db[:, column]),
        delay_s=finite_list(performance.delay_s[:, column]),
    )


def carrier_step_series(run: CarrierRun) -> CarrierStepSeries:
    """Series of a carrier run and of each of its terminals."""
    return CarrierStepSeries(
        carrier_id=run.carrier_id,
        entry_index=_int_list(run.entry_index),
        throughput_bps=finite_list(run.performance.carrier_throughput_bps),
        goodput_bps=finite_list(run.performance.carrier_goodput_bps),
        terminals=[terminal_step_series(run, column=column) for column in range(len(run.terminal_ids))],
    )


def asset_step_series(usage: UsageSeries) -> AssetStepSeries:
    """Use of one interface resource per step and its capacity (``None`` when unknown)."""
    key = usage.key
    capacity = finite_list([usage.capacity])[0]
    return AssetStepSeries(
        node_kind=key.node_kind,
        node_id=key.node_id,
        port=key.port,
        direction=key.direction.value,
        resource=key.resource.value,
        capacity=capacity,
        used=finite_list(usage.used),
    )


def run_series(result: SimulationResult) -> RunSeries:
    """Per-step series of every carrier, terminal and asset of a run."""
    return RunSeries(
        offsets_s=[float(offset) for offset in result.offsets_s],
        carriers=[carrier_step_series(run) for run in result.carriers],
        assets=[asset_step_series(usage) for usage in result.assets],
    )
