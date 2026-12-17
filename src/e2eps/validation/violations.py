"""Violation records and the validation report (ADR-E2EPS-033).

A violation is one element (an entry, terminal, link or antenna) breaking one rule. Step-based rules give the first
failing step, the number of failing steps and the worst measured value against the limit, instead of one record per
step. Tier 0 (references) and tier 1 (geometry and optical terminal count) reject the plan; tier 2 (RF power and
optical capacity budgets) only flags it.
"""

from collections import Counter
from collections.abc import Iterable
from enum import IntEnum, StrEnum

import numpy as np
from numpy.typing import ArrayLike
from pydantic import BaseModel, ConfigDict


class Tier(IntEnum):
    REFERENCES = 0
    GEOMETRY = 1
    BUDGET = 2


REJECTING_TIERS = frozenset({Tier.REFERENCES, Tier.GEOMETRY})


class Rule(StrEnum):
    UNKNOWN_CARRIER = "unknown_carrier"
    UNKNOWN_NODE = "unknown_node"
    NOT_USER_TERMINAL = "not_user_terminal"
    HOP_INTERFACE = "hop_interface"
    TERMINAL_CARRIER_OVERLAP = "terminal_carrier_overlap"
    NO_ENTRY_IN_WINDOW = "no_entry_in_window"
    LINE_OF_SIGHT = "line_of_sight"
    MIN_ELEVATION = "min_elevation"
    SCAN_LIMIT = "scan_limit"
    POWER_BUDGET = "power_budget"
    OPTICAL_TERMINAL_COUNT = "optical_terminal_count"
    OPTICAL_CAPACITY = "optical_capacity"


class Violation(BaseModel):
    """One element breaking one rule. Step fields are ``None`` for rules without steps."""

    model_config = ConfigDict(frozen=True)

    tier: Tier
    rule: Rule
    element: str
    message: str
    entry_index: int | None = None
    first_step: int | None = None
    step_count: int | None = None
    measured: float | None = None
    limit: float | None = None


class ValidationReport(BaseModel):
    """``valid`` is True when no tier 0 or tier 1 rule is broken; ``counts`` gives violations per rule."""

    model_config = ConfigDict(frozen=True)

    valid: bool
    violations: tuple[Violation, ...]
    counts: dict[str, int]

    def rejections(self) -> tuple[Violation, ...]:
        return tuple(violation for violation in self.violations if violation.tier in REJECTING_TIERS)


def validation_report(violations: Iterable[Violation]) -> ValidationReport:
    ordered = tuple(sorted(violations, key=lambda violation: violation.tier))
    return ValidationReport(
        valid=not any(violation.tier in REJECTING_TIERS for violation in ordered),
        violations=ordered,
        counts=dict(Counter(violation.rule.value for violation in ordered)),
    )


def failing_steps(failing: ArrayLike, *, steps: ArrayLike) -> tuple[int, int] | None:
    """First failing run step and the number of failing steps, or ``None`` when nothing fails."""
    mask = np.asarray(failing, dtype=np.bool_)
    if not mask.any():
        return None
    return int(np.asarray(steps)[mask][0]), int(mask.sum())


class PlanRejectedError(ValueError):
    """The plan breaks a tier 0 or tier 1 rule; ``report`` holds every violation."""

    def __init__(self, plan_id: str, report: ValidationReport) -> None:
        reasons = "; ".join(violation.message for violation in report.rejections())
        super().__init__(f"plan {plan_id} rejected: {reasons}")
        self.report = report


def require_valid(report: ValidationReport, *, plan_id: str) -> None:
    if not report.valid:
        raise PlanRejectedError(plan_id, report)
