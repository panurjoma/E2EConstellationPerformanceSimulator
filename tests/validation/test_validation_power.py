import numpy as np
import pytest

from e2eps.scenario.models import Scenario
from e2eps.validation.power import over_budget, power_violations, rf_antenna
from e2eps.validation.violations import Rule, Tier


def test_over_budget_is_strict() -> None:
    assert over_budget([1.0, 2.0, 3.0], budget_w=2.0).tolist() == [False, False, True]


def test_rf_antenna_by_node_and_port(scenario: Scenario) -> None:
    sat = scenario.node("sat1")
    assert rf_antenna(sat, port="user") is sat.user_antenna  # type: ignore[union-attr]
    assert rf_antenna(sat, port="feeder") is sat.feeder_antenna  # type: ignore[union-attr]
    assert rf_antenna(scenario.node("gw1"), port="feeder") is scenario.node("gw1").rf_antenna  # type: ignore[union-attr]
    assert rf_antenna(scenario.node("ut1"), port="user") is scenario.node("ut1").antenna  # type: ignore[union-attr]
    with pytest.raises(ValueError, match="node ogs1 has no RF feeder antenna"):
        rf_antenna(scenario.node("ogs1"), port="feeder")


def test_power_violations_flag_peaks_over_budget(scenario: Scenario) -> None:
    rf_power = {("sat1", "user"): np.array([100.0, 250.0, 300.0]), ("ut1", "user"): np.array([1.0, 1.0, 1.0])}
    (violation,) = power_violations(rf_power, scenario=scenario)
    assert (violation.tier, violation.rule, violation.element) == (Tier.BUDGET, Rule.POWER_BUDGET, "sat1 user")
    assert (violation.first_step, violation.step_count, violation.measured, violation.limit) == (1, 2, 300.0, 200.0)
    assert violation.entry_index is None
    assert violation.message == "sat1 user antenna requests up to 300.0 W against a 200.0 W budget at 2 steps from step 1"
