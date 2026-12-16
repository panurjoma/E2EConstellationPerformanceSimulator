"""Plan view of a study: node tracks in geodetic coordinates per step and the scheduled paths of each plan entry.

``paths`` of a terminal follow the scheduled order (beams in plan order, then primary and backups), the same order the
``serving_path`` index of the run series refers to.
"""

from collections.abc import Sequence

import numpy as np
from numpy.typing import ArrayLike
from pydantic import BaseModel, ConfigDict

from e2eps.geometry.wgs84 import ecef_to_geodetic
from e2eps.pipeline.series import finite_list
from e2eps.plan.adaptor import EntrySchedule, schedule_plan, step_offsets_s
from e2eps.plan.models import Plan, TimeBase
from e2eps.position.provider import PositionProvider, keplerian_provider
from e2eps.scenario.adaptor import AnyNode
from e2eps.scenario.models import Satellite, Scenario
from e2eps_perf.units import FloatArray


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class NodeTrack(_Frozen):
    node_id: str
    kind: str
    subtype: str
    lat_deg: list[float | None]
    lon_deg: list[float | None]
    alt_m: list[float | None]


class PathView(_Frozen):
    beam_id: str
    rank: int
    nodes: list[str]


class TerminalPaths(_Frozen):
    terminal_id: str
    paths: list[PathView]


class EntryView(_Frozen):
    entry_index: int
    carrier_id: str
    steps: list[int]
    terminals: list[TerminalPaths]


class PlanView(_Frozen):
    offsets_s: list[float]
    nodes: list[NodeTrack]
    entries: list[EntryView]


def geodetic_tracks_deg(ecef_m: ArrayLike) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Latitude and longitude in degrees and altitude in metres of ECEF positions of shape (..., 3)."""
    lat, lon, alt = ecef_to_geodetic(ecef_m)
    return np.rad2deg(lat), np.rad2deg(lon), alt


def node_subtype(node: AnyNode) -> str:
    """Subtype of a ground node, or the payload type of a satellite."""
    return node.payload.value if isinstance(node, Satellite) else node.subtype.value


def node_tracks(nodes: Sequence[AnyNode], *, provider: PositionProvider, offsets_s: FloatArray) -> list[NodeTrack]:
    """Geodetic track of every node over the steps."""
    states = provider([node.id for node in nodes], offsets_s=offsets_s)
    lat, lon, alt = geodetic_tracks_deg(states.ecef_m)
    return [
        NodeTrack(
            node_id=node.id,
            kind=node.kind,
            subtype=node_subtype(node),
            lat_deg=finite_list(lat[:, column]),
            lon_deg=finite_list(lon[:, column]),
            alt_m=finite_list(alt[:, column]),
        )
        for column, node in enumerate(nodes)
    ]


def entry_view(schedule: EntrySchedule) -> EntryView:
    """Steps and scheduled paths of one plan entry."""
    return EntryView(
        entry_index=schedule.entry_index,
        carrier_id=schedule.carrier_id,
        steps=[int(step) for step in schedule.steps],
        terminals=[
            TerminalPaths(
                terminal_id=terminal.terminal_id,
                paths=[PathView(beam_id=path.beam_id, rank=path.rank, nodes=list(path.nodes)) for path in terminal.paths],
            )
            for terminal in schedule.terminals
        ],
    )


def plan_view(
    plan: Plan, scenario: Scenario, time_base: TimeBase, *, position_provider: PositionProvider | None = None
) -> PlanView:
    """Node tracks of the whole scenario and the scheduled entries of the plan over the run steps."""
    provider = position_provider or keplerian_provider(scenario, epoch_utc=time_base.epoch_utc)
    offsets = step_offsets_s(window_s=time_base.window_s, step_s=time_base.step_s)
    return PlanView(
        offsets_s=[float(offset) for offset in offsets],
        nodes=node_tracks(scenario.nodes, provider=provider, offsets_s=offsets),
        entries=[entry_view(schedule) for schedule in schedule_plan(plan, time_base=time_base)],
    )
