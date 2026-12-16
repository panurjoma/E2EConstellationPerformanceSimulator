import numpy as np
import pytest

from e2eps.kpi.stats import (
    jain_index,
    masked_mean,
    masked_percentiles,
    mean_abs_change,
    outage_runs,
    outage_stats,
    ratio,
    switch_count,
)


def test_masked_percentiles_use_valid_samples_and_give_nan_when_none() -> None:
    values = np.array([[1.0, 5.0], [3.0, np.inf], [100.0, 7.0]])
    valid = np.array([[True, False], [True, False], [False, False]])

    result = masked_percentiles(values, valid=valid, q=(0.0, 50.0, 100.0))

    assert result[:, 0].tolist() == [1.0, 2.0, 3.0]
    assert np.isnan(result[:, 1]).all()


def test_masked_mean() -> None:
    assert masked_mean([1.0, np.inf, 3.0], valid=[True, False, True]) == 2.0
    assert np.isnan(masked_mean([1.0], valid=[False]))


def test_outage_runs_measure_consecutive_true_samples() -> None:
    assert outage_runs([True, True, False, True, False, False, True, True, True]).tolist() == [2, 1, 3]
    assert outage_runs([False, False]).tolist() == []


def test_outage_stats_count_runs_and_mean_time_between_outages() -> None:
    stats = outage_stats(available=[True, False, False, True, False, True], scheduled=[True] * 6, step_s=10.0)

    assert stats == (2, 15.0, 20.0, 15.0)


def test_unscheduled_steps_end_an_outage_and_are_not_up_time() -> None:
    stats = outage_stats(available=[False, False, False, True], scheduled=[True, False, True, False], step_s=1.0)

    assert stats.events == 2 and stats.max_s == 1.0 and stats.mtbo_s == 0.0


def test_outage_stats_without_outages() -> None:
    assert outage_stats(available=[True, True], scheduled=[True, True], step_s=1.0) == (0, 0.0, 0.0, float("inf"))


def test_switch_count_skips_outages() -> None:
    serving = [0, 0, -1, 0, 1, 1, -1, 0]
    served = [s >= 0 for s in serving]

    assert switch_count(serving, served=served) == 2


def test_mean_abs_change_uses_consecutive_valid_pairs() -> None:
    values = np.array([[1.0, 0.0], [2.0, 4.0], [np.inf, 5.0], [5.0, 3.0]])
    valid = np.isfinite(values)

    assert mean_abs_change(values, valid=valid) == pytest.approx((1.0 + 4.0 + 1.0 + 2.0) / 4)
    assert np.isnan(mean_abs_change([1.0], valid=[True]))


def test_jain_index() -> None:
    assert jain_index([1.0, 1.0, 1.0]) == pytest.approx(1.0)
    assert jain_index([1.0, 0.0, 0.0, 0.0]) == pytest.approx(0.25)
    assert np.isnan(jain_index([])) and np.isnan(jain_index([0.0, 0.0]))


def test_ratio() -> None:
    assert ratio(1.0, 4.0) == 0.25
    assert np.isnan(ratio(1.0, 0.0))
