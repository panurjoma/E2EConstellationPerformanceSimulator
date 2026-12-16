import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest
from numpy.typing import ArrayLike

from e2eps.plan.models import Plan, TimeBase
from e2eps.position.provider import NodeStates
from e2eps.scenario.models import Scenario
from e2eps.validation.validate import _no_entry_violation, validate_plan
from e2eps.validation.violations import Rule, Tier

GOLDEN = Path(__file__).parents[1] / "pipeline" / "golden"


@pytest.fixture()
def golden() -> tuple[Plan, Scenario, TimeBase]:
    return (
        Plan.model_validate_json((GOLDEN / "plan.json").read_text()),
        Scenario.model_validate_json((GOLDEN / "scenario.json").read_text()),
        TimeBase.model_validate_json((GOLDEN / "time_base.json").read_text()),
    )


def _unused_provider(node_ids: Sequence[str], *, offsets_s: ArrayLike) -> NodeStates:
    raise AssertionError("tiers 1 and 2 must not run after a tier 0 failure")


def test_no_entry_violation(golden: tuple[Plan, Scenario, TimeBase]) -> None:
    violation = _no_entry_violation(golden[0])
    assert (violation.tier, violation.rule, violation.element) == (Tier.REFERENCES, Rule.NO_ENTRY_IN_WINDOW, "golden-plan")


def test_validate_plan_flags_power_on_the_golden_plan(golden: tuple[Plan, Scenario, TimeBase]) -> None:
    report = validate_plan(*golden)
    assert report.valid
    assert report.counts == {"power_budget": 1}


def test_validate_plan_stops_after_tier_0(golden: tuple[Plan, Scenario, TimeBase]) -> None:
    plan, scenario, _ = golden
    late = TimeBase(epoch_utc=datetime(2026, 1, 2, tzinfo=UTC), window_s=60.0, step_s=10.0)
    report = validate_plan(plan, scenario, late, position_provider=_unused_provider)
    assert not report.valid
    assert report.counts == {"no_entry_in_window": 1}
    data = json.loads((GOLDEN / "plan.json").read_text())
    data["entries"][0]["carrier_id"] = "c9"
    report = validate_plan(Plan.model_validate(data), scenario, golden[2], position_provider=_unused_provider)
    assert report.counts == {"unknown_carrier": 1}
