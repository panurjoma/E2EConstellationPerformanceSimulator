"""Pydantic plan schema v2 (ADR-E2EPS-015, 017, 018, 021, 022). Only structural checks; catalogue references and the
endpoint kind (user terminal or gateway) are checked by the Constraint Validator."""

from datetime import timedelta
from enum import Enum
from itertools import pairwise
from typing import Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, PositiveFloat, model_validator

SHARE_TOLERANCE = 1e-9


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class InterferenceMode(str, Enum):
    """How the plan delta combines with computed interference (ADR-E2EPS-017).

    Plans accept only ``delta_only`` until computed co-frequency interference exists (ADR-E2EPS-034).
    """

    COMPUTED = "computed"
    COMPUTED_PLUS_DELTA = "computed_plus_delta"
    DELTA_ONLY = "delta_only"


SUPPORTED_INTERFERENCE_MODES = frozenset({InterferenceMode.DELTA_ONLY})


class TimeBase(_Frozen):
    """Run time base (ADR-E2EPS-018): step ``k`` is at ``epoch_utc + k * step_s`` for ``k * step_s < window_s``."""

    epoch_utc: AwareDatetime
    window_s: PositiveFloat
    step_s: PositiveFloat


class TerminalAssignment(_Frozen):
    """A terminal served by the carrier, with its offered load for the entry interval.

    ``share`` is the fraction of the carrier's airtime (time or bandwidth) reserved for it (ADR-E2EPS-023).
    """

    terminal_id: str = Field(min_length=1)
    share: float = Field(ge=0, le=1)
    demand_bps: float = Field(ge=0)


class NodeInterference(_Frozen):
    """Plan interference delta of this entry's carrier at one path node, as SINR degradation in dB (ADR-E2EPS-028).

    It is per carrier (the plan entry) and per link, so carriers, or the same carrier arriving from different
    directions, can see different values at one node. ``rx_db`` applies to the hop arriving at the node, ``tx_db`` to
    the hop leaving it. An absent side has no delta;
    the first node has no receive side and the last no transmit side. Optical sides take none (checked against the
    scenario by the Network State Builder).
    """

    rx_db: float | None = Field(default=None, ge=0)
    tx_db: float | None = Field(default=None, ge=0)


class NodePath(_Frozen):
    """Nodes in signal-flow order, so hop ``i`` goes from ``nodes[i]`` to ``nodes[i + 1]``.

    ``tx_power_w[i]`` is the power the transmitter of hop ``i`` allocates to this carrier; ``interference``
    holds one ``NodeInterference`` per node for the whole entry interval (ADR-E2EPS-028).
    """

    nodes: tuple[str, ...] = Field(min_length=2)
    tx_power_w: tuple[PositiveFloat, ...]
    interference: tuple[NodeInterference, ...] | None = None

    @property
    def hop_count(self) -> int:
        return len(self.nodes) - 1

    @property
    def links(self) -> tuple[tuple[str, str], ...]:
        """(transmitter, receiver) of every hop."""
        return tuple(pairwise(self.nodes))

    @property
    def link_deltas_db(self) -> tuple[tuple[float | None, float | None], ...]:
        """(tx, rx) plan delta of every hop: hop ``i`` takes node ``i``'s tx side and node ``i + 1``'s rx side."""
        if self.interference is None:
            return ((None, None),) * self.hop_count
        return tuple((sender.tx_db, receiver.rx_db) for sender, receiver in pairwise(self.interference))

    @model_validator(mode="after")
    def _check_path(self) -> Self:
        if len(set(self.nodes)) != len(self.nodes):
            raise ValueError("a path must not visit a node twice")
        if len(self.tx_power_w) != self.hop_count:
            raise ValueError(f"tx_power_w needs one value per hop ({self.hop_count})")
        if self.interference is not None:
            if len(self.interference) != len(self.nodes):
                raise ValueError(f"interference needs one entry per node ({len(self.nodes)})")
            if self.interference[0].rx_db is not None or self.interference[-1].tx_db is not None:
                raise ValueError("interference: the first node has no rx side and the last node no tx side")
        return self


class TerminalRoute(_Frozen):
    """The single path of one terminal; it starts (return) or ends (forward) at the terminal."""

    terminal_id: str = Field(min_length=1)
    path: NodePath

    @model_validator(mode="after")
    def _check_endpoint(self) -> Self:
        if self.terminal_id not in (self.path.nodes[0], self.path.nodes[-1]):
            raise ValueError(f"the path of terminal {self.terminal_id} must start or end at it")
        return self


class BeamAssignment(_Frozen):
    """One beam carrying the carrier, with a route per terminal it serves."""

    beam_id: str = Field(min_length=1)
    routes: tuple[TerminalRoute, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check_unique_terminals(self) -> Self:
        terminal_ids = [route.terminal_id for route in self.routes]
        if len(set(terminal_ids)) != len(terminal_ids):
            raise ValueError(f"beam {self.beam_id} routes a terminal twice")
        return self


def _check_single_beam(beams: tuple[BeamAssignment, ...]) -> None:
    """A terminal has exactly one path per entry, so it is routed in one beam only (no overlapping beams)."""
    seen: dict[str, str] = {}
    for beam in beams:
        for route in beam.routes:
            first = seen.setdefault(route.terminal_id, beam.beam_id)
            if first != beam.beam_id:
                raise ValueError(
                    f"terminal {route.terminal_id} is routed in beams {first} and {beam.beam_id}; "
                    "a terminal has one path in one beam per entry"
                )


def _check_shared_links(beams: tuple[BeamAssignment, ...]) -> None:
    """A link shared by several terminal paths of one carrier is one signal, so it must have one transmit power and
    one (tx, rx) interference delta. Different links into or out of the same node may differ (ADR-E2EPS-028)."""
    power: dict[tuple[str, str], float] = {}
    deltas: dict[tuple[str, str], tuple[float | None, float | None]] = {}
    for beam in beams:
        for route in beam.routes:
            path = route.path
            for link, watts, delta in zip(path.links, path.tx_power_w, path.link_deltas_db, strict=True):
                if power.setdefault(link, watts) != watts:
                    raise ValueError(f"link {link[0]}->{link[1]} has different tx_power_w in one entry")
                if deltas.setdefault(link, delta) != delta:
                    raise ValueError(f"link {link[0]}->{link[1]} has different interference deltas in one entry")


class PlanEntry(_Frozen):
    """Assignment of one carrier ID over ``[start_utc, end_utc)``; each terminal has one path in one of its beams."""

    carrier_id: str = Field(min_length=1)
    start_utc: AwareDatetime
    end_utc: AwareDatetime
    terminals: tuple[TerminalAssignment, ...] = Field(min_length=1)
    beams: tuple[BeamAssignment, ...] = Field(min_length=1)
    interference_mode: InterferenceMode = InterferenceMode.DELTA_ONLY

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
        _check_single_beam(self.beams)
        routed = {route.terminal_id for beam in self.beams for route in beam.routes}
        if routed != set(terminal_ids):
            raise ValueError("every terminal needs a route and every route needs a listed terminal")
        if self.interference_mode not in SUPPORTED_INTERFERENCE_MODES:
            raise ValueError(f"interference_mode {self.interference_mode.value} is not supported yet; use delta_only")
        _check_shared_links(self.beams)
        return self

    def paths(self) -> tuple[NodePath, ...]:
        return tuple(route.path for beam in self.beams for route in beam.routes)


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
