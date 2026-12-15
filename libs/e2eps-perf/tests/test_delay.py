import numpy as np
import pytest

from e2eps_perf.delay import SPEED_OF_LIGHT_M_S, path_delay_s, propagation_delay_s, queueing_delay_s


def test_propagation_delay_for_leo_slant_range() -> None:
    assert propagation_delay_s(1200e3) == pytest.approx(4.0e-3, rel=0.01)
    assert propagation_delay_s(SPEED_OF_LIGHT_M_S) == pytest.approx(1.0)


def test_queueing_delay_is_mm1_sojourn_time() -> None:
    result = queueing_delay_s(capacity_bps=[1e6, 1e6], load_bps=[0.0, 0.5e6], packet_bits=1000.0)

    assert result == pytest.approx([1e-3, 2e-3])


def test_queueing_delay_is_infinite_when_saturated() -> None:
    result = queueing_delay_s(capacity_bps=[1e6, 1e6, 0.0], load_bps=[1e6, 2e6, 0.0], packet_bits=1000.0)

    assert np.isinf(result).all()


def test_path_delay_sums_components_over_hops() -> None:
    result = path_delay_s([[1e-3, 2e-3]], processing_s=[[0.5e-3, 0.5e-3]], queueing_s=[[0.0, 1e-3]])

    assert result == pytest.approx([5e-3])
