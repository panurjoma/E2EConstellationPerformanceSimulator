import numpy as np
import pytest

from e2eps_perf.contention import share_airtime, share_capacity_bps, validate_shares


def test_validate_shares_accepts_up_to_one() -> None:
    validate_shares([0.5, 0.5])
    validate_shares([[0.2, 0.3], [1.0, 0.0]])


@pytest.mark.parametrize("share", [[0.6, 0.6], [-0.1, 0.5]])
def test_validate_shares_rejects_invalid_shares(share: list[float]) -> None:
    with pytest.raises(ValueError):
        validate_shares(share)


def test_demand_above_capacity_gives_each_member_its_share() -> None:
    result = share_capacity_bps(capacity_bps=100.0, share=[0.7, 0.3], demand_bps=[500.0, 500.0])

    assert result == pytest.approx([70.0, 30.0])


def test_member_below_its_share_is_capped_and_leftover_is_reused() -> None:
    result = share_capacity_bps(capacity_bps=100.0, share=[0.5, 0.5], demand_bps=[10.0, 500.0])

    assert result == pytest.approx([10.0, 90.0])


def test_leftover_is_redistributed_by_share_among_remaining_members() -> None:
    result = share_capacity_bps(capacity_bps=100.0, share=[0.5, 0.3, 0.2], demand_bps=[20.0, 500.0, 500.0])

    assert result == pytest.approx([20.0, 48.0, 32.0])


def test_total_demand_below_capacity_is_fully_served() -> None:
    result = share_capacity_bps(capacity_bps=100.0, share=[0.5, 0.5], demand_bps=[10.0, 20.0])

    assert result == pytest.approx([10.0, 20.0])


def test_zero_demand_and_zero_capacity() -> None:
    assert share_capacity_bps(capacity_bps=0.0, share=[0.5, 0.5], demand_bps=[10.0, 10.0]).tolist() == [0.0, 0.0]
    assert share_capacity_bps(capacity_bps=50.0, share=[0.5, 0.5], demand_bps=[0.0, 0.0]).tolist() == [0.0, 0.0]


def test_batches_over_steps_with_per_step_capacity() -> None:
    result = share_capacity_bps(capacity_bps=[100.0, 50.0], share=[0.5, 0.5], demand_bps=[[500.0, 500.0], [10.0, 500.0]])

    assert result.tolist() == [[50.0, 50.0], [10.0, 40.0]]
    assert np.all(result.sum(axis=-1) <= np.array([100.0, 50.0]) + 1e-9)


def test_airtime_share_scales_each_member_by_its_own_capacity() -> None:
    result = share_airtime(capacity_bps=[300.0, 100.0], share=[0.5, 0.5], demand_bps=[500.0, 500.0])

    assert result.fraction == pytest.approx([0.5, 0.5])
    assert result.throughput_bps == pytest.approx([150.0, 50.0])
    assert result.available_rate_bps == pytest.approx([150.0, 50.0])


def test_airtime_unused_by_a_capped_member_is_reused() -> None:
    result = share_airtime(capacity_bps=[300.0, 100.0], share=[0.5, 0.5], demand_bps=[60.0, 500.0])

    assert result.fraction == pytest.approx([0.2, 0.8])
    assert result.throughput_bps == pytest.approx([60.0, 80.0])
    assert result.available_rate_bps == pytest.approx([60.0, 80.0])


def test_airtime_left_free_raises_the_available_rate() -> None:
    result = share_airtime(capacity_bps=[300.0, 100.0], share=[0.5, 0.5], demand_bps=[30.0, 20.0])

    assert result.throughput_bps == pytest.approx([30.0, 20.0])
    assert result.available_rate_bps == pytest.approx([300.0 * 0.8, 100.0 * 0.9])


def test_member_without_capacity_uses_no_airtime() -> None:
    result = share_airtime(capacity_bps=[[0.0, 100.0]], share=[0.5, 0.5], demand_bps=[50.0, 500.0])

    assert result.fraction.tolist() == [[0.0, 1.0]]
    assert result.throughput_bps.tolist() == [[0.0, 100.0]]
    assert result.available_rate_bps.tolist() == [[0.0, 100.0]]
