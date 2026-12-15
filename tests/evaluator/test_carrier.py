import numpy as np
import pytest

from e2eps.evaluator.carrier import evaluate_carrier, serve_terminals
from e2eps.evaluator.models import PathPerformance
from e2eps_perf.diagnostics import ReasonCode


def _path(*, available: list[bool], capacity: float, delay: float, reason: ReasonCode) -> PathPerformance:
    steps = len(available)
    return PathPerformance(
        sinr_db=np.zeros(steps),
        modcod_index=np.zeros(steps, dtype=np.int64),
        margin_db=np.zeros(steps),
        capacity_bps=np.where(available, capacity, 0.0),
        delay_s=np.full(steps, delay),
        available=np.array(available),
        reason=np.where(available, ReasonCode.OK, reason).astype(np.int64),
    )


def test_primary_path_serves_while_available_and_backup_takes_over() -> None:
    primary = _path(available=[True, False, False], capacity=100.0, delay=0.01, reason=ReasonCode.HOP_DOWN)
    backup = _path(available=[True, True, False], capacity=60.0, delay=0.02, reason=ReasonCode.FAULT)

    result = evaluate_carrier([primary, backup])

    assert result.serving_path.tolist() == [0, 1, -1]
    assert result.capacity_bps.tolist() == [100.0, 60.0, 0.0]
    assert result.available.tolist() == [True, True, False]
    assert result.delay_s[:2] == pytest.approx([0.01, 0.02])
    assert np.isinf(result.delay_s[2])
    assert result.reason.tolist() == [ReasonCode.OK, ReasonCode.OK, ReasonCode.HOP_DOWN]


def test_carrier_requires_a_path() -> None:
    with pytest.raises(ValueError, match="at least one path"):
        evaluate_carrier([])


def test_serve_terminals_splits_carrier_capacity_by_plan_share() -> None:
    carrier = evaluate_carrier([_path(available=[True, False], capacity=100.0, delay=0.01, reason=ReasonCode.FAULT)])

    result = serve_terminals(carrier, share=[0.5, 0.5], demand_bps=[[10.0, 500.0], [10.0, 500.0]])

    assert result.tolist() == [[10.0, 90.0], [0.0, 0.0]]


def test_serve_terminals_rejects_shares_above_one() -> None:
    carrier = evaluate_carrier([_path(available=[True], capacity=100.0, delay=0.01, reason=ReasonCode.FAULT)])

    with pytest.raises(ValueError):
        serve_terminals(carrier, share=[0.7, 0.7], demand_bps=[[1.0, 1.0]])
