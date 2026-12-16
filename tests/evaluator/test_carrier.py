import dataclasses

import numpy as np
import pytest

from e2eps.evaluator.carrier import _stack_terminals, evaluate_carrier, evaluate_terminals
from e2eps.evaluator.models import CarrierPerformance, PathPerformance
from e2eps_perf.diagnostics import ReasonCode

PACKET_BITS = 1.0


def _path(*, available: list[bool], capacity: float, base_delay: float, reason: ReasonCode, loss: float = 0.0) -> PathPerformance:
    steps = len(available)
    return PathPerformance(
        sinr_db=np.zeros(steps),
        modcod_index=np.zeros(steps, dtype=np.int64),
        margin_db=np.zeros(steps),
        capacity_bps=np.where(available, capacity, 0.0),
        base_delay_s=np.full(steps, base_delay),
        delay_s=np.full(steps, base_delay + 1.0),
        loss_rate=np.full(steps, loss),
        available=np.array(available),
        reason=np.where(available, ReasonCode.OK, reason).astype(np.int64),
    )


def _link(*, available: list[bool], capacity: float, base_delay: float = 0.0, loss: float = 0.0) -> CarrierPerformance:
    return evaluate_carrier(
        [_path(available=available, capacity=capacity, base_delay=base_delay, reason=ReasonCode.HOP_DOWN, loss=loss)]
    )


def test_primary_path_serves_while_available_and_backup_takes_over() -> None:
    primary = _path(available=[True, False, False], capacity=100.0, base_delay=0.01, reason=ReasonCode.HOP_DOWN, loss=0.1)
    backup = _path(available=[True, True, False], capacity=60.0, base_delay=0.02, reason=ReasonCode.FAULT, loss=0.2)

    result = evaluate_carrier([primary, backup])

    assert result.serving_path.tolist() == [0, 1, -1]
    assert result.capacity_bps.tolist() == [100.0, 60.0, 0.0]
    assert result.loss_rate.tolist() == [0.1, 0.2, 1.0]
    assert result.available.tolist() == [True, True, False]
    assert result.base_delay_s[:2] == pytest.approx([0.01, 0.02])
    assert result.delay_s[:2] == pytest.approx([1.01, 1.02])
    assert np.isinf(result.base_delay_s[2]) and np.isinf(result.delay_s[2])
    assert result.reason.tolist() == [ReasonCode.OK, ReasonCode.OK, ReasonCode.HOP_DOWN]


def test_carrier_requires_a_path() -> None:
    with pytest.raises(ValueError, match="at least one path"):
        evaluate_carrier([])


def test_carrier_reports_the_serving_path_link_quality() -> None:
    primary = _path(available=[True, False, False], capacity=100.0, base_delay=0.0, reason=ReasonCode.HOP_DOWN)
    backup = _path(available=[True, True, False], capacity=60.0, base_delay=0.0, reason=ReasonCode.HOP_DOWN)
    primary = dataclasses.replace(primary, sinr_db=np.full(3, 10.0), margin_db=np.full(3, 2.0), modcod_index=np.full(3, 5))
    backup = dataclasses.replace(backup, sinr_db=np.full(3, 6.0), margin_db=np.full(3, 1.0), modcod_index=np.full(3, 2))

    result = evaluate_carrier([primary, backup])
    terminals = evaluate_terminals([result], share=[1.0], demand_bps=[1.0], packet_bits=PACKET_BITS)

    assert result.sinr_db.tolist()[:2] == [10.0, 6.0] and np.isnan(result.sinr_db[2])
    assert result.margin_db.tolist()[:2] == [2.0, 1.0] and np.isnan(result.margin_db[2])
    assert result.modcod_index.tolist() == [5, 2, -1]
    assert terminals.modcod_index[:, 0].tolist() == [5, 2, -1]
    assert terminals.sinr_db.shape == terminals.margin_db.shape == (3, 1)


def test_stack_terminals_puts_terminals_on_the_last_axis() -> None:
    assert _stack_terminals([np.array([1, 2]), np.array([3, 4])]).tolist() == [[1, 3], [2, 4]]


def test_terminals_share_airtime_at_their_own_capacity() -> None:
    links = [_link(available=[True], capacity=300.0), _link(available=[True], capacity=100.0)]

    result = evaluate_terminals(links, share=[0.5, 0.5], demand_bps=[500.0, 500.0], packet_bits=PACKET_BITS)

    assert result.airtime_fraction.tolist() == [[0.5, 0.5]]
    assert result.throughput_bps.tolist() == [[150.0, 50.0]]
    assert result.carrier_throughput_bps.tolist() == [200.0]
    assert result.capacity_bps.tolist() == [[300.0, 100.0]]
    assert np.isinf(result.delay_s).all()


def test_unused_airtime_goes_to_the_other_terminal() -> None:
    links = [_link(available=[True], capacity=300.0), _link(available=[True], capacity=100.0)]

    result = evaluate_terminals(links, share=[0.5, 0.5], demand_bps=[60.0, 500.0], packet_bits=PACKET_BITS)

    assert result.airtime_fraction == pytest.approx(np.array([[0.2, 0.8]]))
    assert result.throughput_bps == pytest.approx(np.array([[60.0, 80.0]]))


def test_terminal_delay_queues_its_demand_on_the_airtime_others_leave_free() -> None:
    links = [_link(available=[True], capacity=300.0, base_delay=0.01), _link(available=[True], capacity=100.0, base_delay=0.02)]

    result = evaluate_terminals(links, share=[0.5, 0.5], demand_bps=[30.0, 20.0], packet_bits=PACKET_BITS)

    assert result.throughput_bps == pytest.approx(np.array([[30.0, 20.0]]))
    assert result.delay_s == pytest.approx(np.array([[0.01 + 1 / (240.0 - 30.0), 0.02 + 1 / (90.0 - 20.0)]]))


def test_unserved_terminal_gets_nothing_and_frees_its_airtime() -> None:
    links = [_link(available=[True, False], capacity=300.0), _link(available=[True, True], capacity=100.0)]

    result = evaluate_terminals(links, share=[0.5, 0.5], demand_bps=[[500.0, 500.0], [500.0, 500.0]], packet_bits=PACKET_BITS)

    assert result.throughput_bps.tolist() == [[150.0, 50.0], [0.0, 100.0]]
    assert result.available.tolist() == [[True, True], [False, True]]
    assert result.serving_path.tolist() == [[0, 0], [-1, 0]]
    assert result.reason.tolist() == [[ReasonCode.OK, ReasonCode.OK], [ReasonCode.HOP_DOWN, ReasonCode.OK]]
    assert np.isinf(result.delay_s[1, 0])


def test_goodput_removes_the_serving_path_loss_from_throughput() -> None:
    links = [_link(available=[True, False], capacity=300.0, loss=0.1), _link(available=[True, True], capacity=100.0)]

    result = evaluate_terminals(links, share=[0.5, 0.5], demand_bps=[500.0, 500.0], packet_bits=PACKET_BITS)

    assert result.loss_rate.tolist() == [[0.1, 0.0], [1.0, 0.0]]
    assert result.goodput_bps == pytest.approx(np.array([[135.0, 50.0], [0.0, 100.0]]))
    assert result.carrier_goodput_bps == pytest.approx([185.0, 100.0])


def test_evaluate_terminals_rejects_bad_input() -> None:
    link = _link(available=[True], capacity=100.0)

    with pytest.raises(ValueError, match="at least one terminal"):
        evaluate_terminals([], share=[], demand_bps=[], packet_bits=PACKET_BITS)
    with pytest.raises(ValueError):
        evaluate_terminals([link, link], share=[0.7, 0.7], demand_bps=[1.0, 1.0], packet_bits=PACKET_BITS)
