"""Constraint Validator entry point (ADR-E2EPS-014, 033).

Tier 0 runs first. Tiers 1 and 2 need valid references, so they run only when tier 0 passes; both then run so the
report lists every geometry, optical and power violation at once.
"""

from e2eps.network.state import rf_power_w
from e2eps.plan.adaptor import schedule_plan, step_offsets_s
from e2eps.plan.models import Plan, TimeBase
from e2eps.position.provider import PositionProvider, keplerian_provider
from e2eps.scenario.models import Scenario
from e2eps.validation.geometry import geometry_violations
from e2eps.validation.optical import optical_violations
from e2eps.validation.power import power_violations
from e2eps.validation.references import reference_violations, terminal_overlap_violations
from e2eps.validation.violations import Rule, Tier, ValidationReport, Violation, validation_report


def _no_entry_violation(plan: Plan) -> Violation:
    return Violation(
        tier=Tier.REFERENCES,
        rule=Rule.NO_ENTRY_IN_WINDOW,
        element=plan.plan_id,
        message=f"plan {plan.plan_id} has no entry inside the run window",
    )


def validate_plan(
    plan: Plan, scenario: Scenario, time_base: TimeBase, *, position_provider: PositionProvider | None = None
) -> ValidationReport:
    """Check references (tier 0), then primary-path geometry and optical terminal count (tier 1), and RF power and
    optical capacity budgets (tier 2), over the run."""
    violations = reference_violations(plan, scenario=scenario)
    schedules = schedule_plan(plan, time_base=time_base)
    if not schedules:
        violations.append(_no_entry_violation(plan))
    violations += terminal_overlap_violations(schedules)
    if violations:
        return validation_report(violations)
    offsets = step_offsets_s(window_s=time_base.window_s, step_s=time_base.step_s)
    provider = position_provider or keplerian_provider(scenario, epoch_utc=time_base.epoch_utc)
    violations += geometry_violations(schedules, scenario=scenario, provider=provider, offsets_s=offsets)
    violations += optical_violations(schedules, scenario=scenario, step_count=offsets.size)
    violations += power_violations(rf_power_w(schedules, scenario=scenario, step_count=offsets.size), scenario=scenario)
    return validation_report(violations)
