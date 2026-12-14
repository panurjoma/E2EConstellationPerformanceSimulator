import numpy as np
import pytest

from e2eps_perf.sinr import (
    _inverse,
    _segment_index,
    combine_frame_error,
    combine_transparent,
    hop_sinr_linear,
    segment_sinr,
)
from e2eps_perf.units import linear_to_db


def test_hop_sinr_is_carrier_over_noise_plus_interference() -> None:
    result = hop_sinr_linear(carrier_w=[10.0, 10.0], noise_w=[1.0, 1.0], interference_w=[0.0, 1.0])

    assert result == pytest.approx([10.0, 5.0])


def test_hop_sinr_edge_cases() -> None:
    result = hop_sinr_linear(carrier_w=[1.0, 0.0], noise_w=[0.0, 0.0], interference_w=[0.0, 0.0])

    assert np.isinf(result[0])
    assert result[1] == 0.0


def test_inverse_maps_zero_to_inf_and_inf_to_zero() -> None:
    result = _inverse(np.array([0.0, np.inf, 4.0]))

    assert np.isinf(result[0])
    assert result[1:] == pytest.approx([0.0, 0.25])


def test_transparent_two_equal_hops_lose_three_db() -> None:
    total = combine_transparent([10.0, 10.0])

    assert total == pytest.approx(5.0)
    assert linear_to_db(total) == pytest.approx(linear_to_db(10.0) - 3.0103, abs=1e-3)


def test_transparent_weakest_hop_dominates() -> None:
    assert combine_transparent([100.0, 10.0]) == pytest.approx(1.0 / (0.01 + 0.1))


def test_transparent_unavailable_hop_gives_no_service() -> None:
    assert combine_transparent([100.0, 0.0]) == 0.0


def test_transparent_perfect_hops_stay_infinite() -> None:
    assert np.isinf(combine_transparent([np.inf, np.inf]))


def test_transparent_supports_batches_and_axis() -> None:
    result = combine_transparent(np.array([[10.0, 10.0], [100.0, 100.0]]))

    assert result == pytest.approx([5.0, 50.0])


def test_segment_index_counts_regenerating_nodes_before_each_hop() -> None:
    regenerates = np.array([True, False, True, False])

    assert _segment_index(regenerates).tolist() == [0, 1, 1, 2]


def test_segment_sinr_without_regeneration_matches_transparent() -> None:
    hops = np.array([10.0, 20.0, 40.0])

    result = segment_sinr(hops, regenerates_after=np.zeros(3, dtype=bool))

    assert result.sinr[0] == pytest.approx(combine_transparent(hops))
    assert result.valid.tolist() == [True, False, False]
    assert np.isnan(result.sinr[1:]).all()


def test_segment_sinr_regenerative_node_breaks_the_chain() -> None:
    hops = np.array([10.0, 20.0, 40.0])

    result = segment_sinr(hops, regenerates_after=np.array([True, False, False]))

    assert result.sinr[:2] == pytest.approx([10.0, combine_transparent([20.0, 40.0])])
    assert result.valid.tolist() == [True, True, False]


def test_segment_sinr_all_regenerative_keeps_each_hop() -> None:
    hops = np.array([[10.0, 20.0, 40.0]])

    result = segment_sinr(hops, regenerates_after=np.ones((1, 3), dtype=bool))

    assert result.sinr == pytest.approx(hops)
    assert result.valid.all()


def test_segment_sinr_rejects_shape_mismatch() -> None:
    with pytest.raises(ValueError, match="same shape"):
        segment_sinr([1.0, 2.0], regenerates_after=[True])


def test_combine_frame_error_multiplies_success_probabilities() -> None:
    assert combine_frame_error([0.1, 0.2]) == pytest.approx(1 - 0.9 * 0.8)


def test_combine_frame_error_ignores_invalid_segments() -> None:
    result = combine_frame_error([0.1, 0.9], valid=[True, False])

    assert result == pytest.approx(0.1)
