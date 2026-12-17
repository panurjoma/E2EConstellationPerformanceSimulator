import pytest

from e2eps.validation.violations import (
    REJECTING_TIERS,
    PlanRejectedError,
    Rule,
    Tier,
    Violation,
    failing_steps,
    require_valid,
    validation_report,
)


def _violation(tier: Tier, rule: Rule, message: str = "m") -> Violation:
    return Violation(tier=tier, rule=rule, element="x", message=message)


def test_rejecting_tiers_are_references_and_geometry() -> None:
    assert REJECTING_TIERS == {Tier.REFERENCES, Tier.GEOMETRY}


def test_validation_report_sorts_by_tier_and_counts_rules() -> None:
    report = validation_report(
        [
            _violation(Tier.BUDGET, Rule.POWER_BUDGET),
            _violation(Tier.GEOMETRY, Rule.SCAN_LIMIT),
            _violation(Tier.GEOMETRY, Rule.SCAN_LIMIT),
        ]
    )
    assert not report.valid
    assert [violation.tier for violation in report.violations] == [Tier.GEOMETRY, Tier.GEOMETRY, Tier.BUDGET]
    assert report.counts == {"scan_limit": 2, "power_budget": 1}
    assert report.rejections() == report.violations[:2]


def test_validation_report_with_only_flags_is_valid() -> None:
    report = validation_report([_violation(Tier.BUDGET, Rule.POWER_BUDGET)])
    assert report.valid
    assert report.rejections() == ()
    assert validation_report([]).valid


def test_failing_steps_gives_the_first_run_step_and_count() -> None:
    assert failing_steps([False, True, True], steps=[10, 11, 12]) == (11, 2)
    assert failing_steps([False, False], steps=[0, 1]) is None


def test_require_valid_raises_with_the_rejection_messages() -> None:
    require_valid(validation_report([_violation(Tier.BUDGET, Rule.POWER_BUDGET, "flag")]), plan_id="p")
    report = validation_report(
        [_violation(Tier.REFERENCES, Rule.UNKNOWN_NODE, "a"), _violation(Tier.BUDGET, Rule.POWER_BUDGET, "b")]
    )
    with pytest.raises(PlanRejectedError, match=r"^plan p rejected: a$") as error:
        require_valid(report, plan_id="p")
    assert error.value.report is report
    assert isinstance(error.value, ValueError)
