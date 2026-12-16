import math

import numpy as np
import pytest

from e2eps.kpi.asset import _as_usage, over_capacity, pooled_utilisation, usage_stats

USED = [[1.0, 2.0], [3.0, 0.0], [0.0, 0.0], [5.0, 5.0]]


def test_as_usage_checks_shapes() -> None:
    with pytest.raises(ValueError, match="shape"):
        _as_usage([1.0, 2.0], [1.0])
    with pytest.raises(ValueError, match="shape"):
        _as_usage(USED, [1.0])
    with pytest.raises(ValueError, match="at least one step"):
        _as_usage(np.zeros((0, 1)), [1.0])


def test_pooled_utilisation_is_a_ratio_of_sums_over_known_capacities() -> None:
    assert pooled_utilisation(USED, capacity=[4.0, 10.0]) == pytest.approx(np.array([3.0, 3.0, 0.0, 10.0]) / 14.0)
    assert pooled_utilisation(USED, capacity=[np.nan, 10.0]) == pytest.approx([0.2, 0.0, 0.0, 0.5])
    assert np.isnan(pooled_utilisation(USED, capacity=[np.nan, 0.0])).all()


def test_over_capacity_flags_any_member_above_its_own_capacity() -> None:
    assert over_capacity(USED, capacity=[4.0, 10.0]).tolist() == [False, False, False, True]
    assert over_capacity(USED, capacity=[np.nan, 4.0]).tolist() == [False, False, False, True]
    assert not over_capacity([[4.0]], capacity=[4.0]).any()


def test_usage_stats_over_every_step_with_idle_steps_as_zero() -> None:
    stats = usage_stats(USED, capacity=[4.0, 10.0])

    assert stats.capacity == 14.0
    assert (stats.used_mean, stats.used_peak) == (4.0, 10.0)
    assert stats.used_p95 == pytest.approx(8.95)
    assert stats.utilisation_mean == pytest.approx(4.0 / 14.0)
    assert stats.utilisation_peak == pytest.approx(10.0 / 14.0)
    assert stats.utilisation_p95 == pytest.approx(8.95 / 14.0)
    assert stats.over_capacity_fraction == 0.25


def test_usage_stats_without_a_usable_capacity_reports_the_use_only() -> None:
    unknown = usage_stats(USED, capacity=[np.nan, np.nan])
    assert unknown.used_mean == 4.0
    assert all(math.isnan(value) for value in (unknown.capacity, unknown.utilisation_mean, unknown.over_capacity_fraction))

    zero = usage_stats([[0.0], [1.0]], capacity=[0.0])
    assert zero.capacity == 0.0 and math.isnan(zero.utilisation_peak)
    assert zero.over_capacity_fraction == 0.5
