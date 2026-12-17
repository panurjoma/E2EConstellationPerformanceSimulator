"""Tier 2: requested RF power of each transmitting antenna against its power budget, per step; flagged, never
rejected, because the Network State Builder scales over-budget antennas down (ADR-E2EPS-014, 027, 033)."""

import numpy as np
from numpy.typing import ArrayLike

from e2eps.network.state import InterfaceKey
from e2eps.scenario.adaptor import AnyNode
from e2eps.scenario.models import Gateway, RfAntenna, Satellite, Scenario
from e2eps.validation.violations import Rule, Tier, Violation, failing_steps
from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray


def over_budget(power_w: ArrayLike, *, budget_w: float) -> BoolArray:
    return np.asarray(power_w, dtype=np.float64) > budget_w


def rf_antenna(node: AnyNode, *, port: str) -> RfAntenna:
    """The RF antenna behind a transmitting interface key: a satellite's ``user`` or ``feeder`` antenna, otherwise the
    node's only RF antenna. Raises ``ValueError`` when the node has none (tier 0 rejects such hops first)."""
    antenna: RfAntenna | None
    if isinstance(node, Satellite):
        antenna = node.user_antenna if port == "user" else node.feeder_antenna
    elif isinstance(node, Gateway):
        antenna = node.rf_antenna
    else:
        antenna = node.antenna
    if antenna is None:
        raise ValueError(f"node {node.id} has no RF {port} antenna")
    return antenna


def power_violations(rf_power: dict[InterfaceKey, FloatArray], *, scenario: Scenario) -> list[Violation]:
    """One violation per antenna whose requested power exceeds its budget at some step, with the peak power."""
    violations = []
    for (node_id, port), power in rf_power.items():
        antenna = rf_antenna(scenario.node(node_id), port=port)
        failing = over_budget(power, budget_w=antenna.power_budget_w)
        summary = failing_steps(failing, steps=np.arange(power.size))
        if summary is None:
            continue
        peak = float(power.max())
        violations.append(
            Violation(
                tier=Tier.BUDGET,
                rule=Rule.POWER_BUDGET,
                element=f"{node_id} {port}",
                first_step=summary[0],
                step_count=summary[1],
                measured=peak,
                limit=antenna.power_budget_w,
                message=(
                    f"{node_id} {port} antenna requests up to {peak:.1f} W against a {antenna.power_budget_w:.1f} W budget "
                    f"at {summary[1]} steps from step {summary[0]}"
                ),
            )
        )
    return violations
