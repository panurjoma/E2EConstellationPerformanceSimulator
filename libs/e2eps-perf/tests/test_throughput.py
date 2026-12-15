import numpy as np
import pytest

from e2eps_perf.throughput import capacity_bps, path_bottleneck_bps, served_bps, symbol_rate_baud


def test_symbol_rate_accounts_for_rolloff() -> None:
    assert symbol_rate_baud(bandwidth_hz=36e6, rolloff=0.2) == pytest.approx(30e6)


def test_capacity_is_symbol_rate_times_bits_per_symbol() -> None:
    result = capacity_bps(bandwidth_hz=[36e6, 36e6], rolloff=0.2, bits_per_symbol=[0.0, 2.0])

    assert result == pytest.approx([0.0, 60e6])


def test_served_is_limited_by_demand_and_capacity() -> None:
    assert served_bps(capacity_bps=[10.0, 10.0], demand_bps=[4.0, 40.0]).tolist() == [4.0, 10.0]


def test_path_bottleneck_ignores_invalid_segments() -> None:
    result = path_bottleneck_bps([[50.0, 20.0, 1.0]], valid=[[True, True, False]])

    assert result.tolist() == [20.0]


def test_path_bottleneck_without_valid_segments_is_infinite() -> None:
    assert np.isinf(path_bottleneck_bps([1.0], valid=[False]))
