import numpy as np
import pytest

from e2eps_perf.contention import _membership, contention_scale, shared_channel_bps


def test_membership_is_one_hot_per_carrier() -> None:
    result = _membership(np.array([0, 1, 0]), 2)

    assert result.tolist() == [[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]]


def test_undersubscribed_channel_is_not_scaled() -> None:
    scale = contention_scale(demand_bps=[10.0, 20.0], channel_capacity_bps=[100.0], channel_ids=[0, 0])

    assert scale.tolist() == [1.0]


def test_oversubscribed_channel_splits_capacity_proportionally_to_demand() -> None:
    result = shared_channel_bps(demand_bps=[30.0, 90.0], channel_capacity_bps=[60.0], channel_ids=[0, 0])

    assert result == pytest.approx([15.0, 45.0])


def test_channels_do_not_interact() -> None:
    result = shared_channel_bps(demand_bps=[30.0, 90.0, 10.0], channel_capacity_bps=[60.0, 50.0], channel_ids=[0, 0, 1])

    assert result == pytest.approx([15.0, 45.0, 10.0])


def test_idle_channel_gives_zero_not_nan() -> None:
    result = shared_channel_bps(demand_bps=[0.0, 0.0], channel_capacity_bps=[0.0], channel_ids=[0, 0])

    assert result.tolist() == [0.0, 0.0]


def test_batches_over_steps() -> None:
    result = shared_channel_bps(
        demand_bps=[[40.0, 40.0], [10.0, 10.0]], channel_capacity_bps=[[40.0], [40.0]], channel_ids=[0, 0]
    )

    assert result.tolist() == [[20.0, 20.0], [10.0, 10.0]]
