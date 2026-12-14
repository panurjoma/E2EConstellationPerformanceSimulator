"""Pydantic plan schema v1 (ADR-E2EPS-015, 017, 018, 021). Only structural checks; catalogue references are checked
by the Constraint Validator."""

from datetime import timedelta
from enum import Enum
from itertools import pairwise
from typing import Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

SHARE_TOLERANCE = 1e-9


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class InterferenceMode(str, Enum):
    """How the plan delta combines with computed interference (ADR-E2EPS-017)."""

    COMPUTED = "computed"
    COMPUTED_PLUS_DELTA = "computed_plus_delta"
    DELTA_ONLY = "delta_only"


class TimeBase(_Frozen):
    """Run time base (ADR-E2EPS-018): step ``k`` is at ``epoch_utc + k * step_s`` for ``k * step_s < window_s``."""

    epoch_utc: AwareDatetime
    window_s: float = Field(gt=0)
    step_s: float = Field(gt=0)


class TerminalAssignment(_Frozen):
    """A terminal served by the carrier, with its contention share and offered load for the entry interval."""

    terminal_id: str = Field(min_length=1)
    share: float = Field(ge=0, le=1)
    demand_bps: float = Field(ge=0)


class NodePath(_Frozen):
    """Ordered shared chain of nodes after the access hop; hop 0 goes from the terminals to ``nodes[0]``.

    The path therefore has ``len(nodes)`` hops and hop ``i`` ends at ``nodes[i]``. ``interference_delta_db`` holds one
    value per hop for the whole entry interval.
    """

    nodes: tuple[str, ...] = Field(min_length=2)
    interference_delta_db: tuple[float, ...] | None = None

    @model_validator(mode="after")
    def _check_delta_length(self) -> Self:
        if self.interference_delta_db is not None and len(self.interference_delta_db) != len(self.nodes):
            raise ValueError(f"interference_delta_db needs one value per hop ({len(self.nodes)})")
        return self


class BeamAssignment(_Frozen):
    """One beam carrying the carrier; ``paths`` are the primary path followed by ordered backups."""

    beam_id: str = Field(min_length=1)
    power_w: float | None = Field(default=None, gt=0)
    paths: tuple[NodePath, ...] = Field(min_length=1)


class PlanEntry(_Frozen):
    """Assignment of one carrier ID over ``[start_utc, end_utc)``; its beams overlap (availability is the OR)."""

    carrier_id: str = Field(min_length=1)
    start_utc: AwareDatetime
    end_utc: AwareDatetime
    terminals: tuple[TerminalAssignment, ...] = Field(min_length=1)
    beams: tuple[BeamAssignment, ...] = Field(min_length=1)
    interference_mode: InterferenceMode = InterferenceMode.COMPUTED

    @model_validator(mode="after")
    def _check_entry(self) -> Self:
        if self.end_utc <= self.start_utc:
            raise ValueError("end_utc must be after start_utc")
        terminal_ids = [terminal.terminal_id for terminal in self.terminals]
        if len(set(terminal_ids)) != len(terminal_ids):
            raise ValueError("terminal_id must be unique within an entry")
        if sum(terminal.share for terminal in self.terminals) > 1 + SHARE_TOLERANCE:
            raise ValueError("terminal shares must sum to at most 1")
        beam_ids = [beam.beam_id for beam in self.beams]
        if len(set(beam_ids)) != len(beam_ids):
            raise ValueError("beam_id must be unique within an entry")
        if self.interference_mode is not InterferenceMode.COMPUTED and any(
            path.interference_delta_db is None for beam in self.beams for path in beam.paths
        ):
            raise ValueError(f"interference_mode {self.interference_mode.value} needs interference_delta_db on every path")
        return self


class Plan(_Frozen):
    """A time-tagged list of carrier assignments for one constellation design."""

    plan_id: str = Field(min_length=1)
    design_id: str = Field(min_length=1)
    entries: tuple[PlanEntry, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check_no_overlap(self) -> Self:
        by_carrier: dict[str, list[PlanEntry]] = {}
        for entry in self.entries:
            by_carrier.setdefault(entry.carrier_id, []).append(entry)
        for carrier_id, entries in by_carrier.items():
            ordered = sorted(entries, key=lambda entry: entry.start_utc)
            for previous, current in pairwise(ordered):
                if current.start_utc < previous.end_utc:
                    raise ValueError(f"entries of carrier {carrier_id} overlap at {current.start_utc.isoformat()}")
        return self


def seconds_since(epoch: AwareDatetime, moment: AwareDatetime) -> float:
    """Seconds from ``epoch`` to ``moment``."""
    return (moment - epoch) / timedelta(seconds=1)
