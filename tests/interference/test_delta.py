import numpy as np
import pytest

from e2eps.interference.delta import combine_interference, delta_degradation, plan_delta_interference_w
from e2eps.link.budget import linear_to_db


def test_delta_degradation_is_the_interference_to_noise_ratio() -> None:
    assert delta_degradation([0.0, 10 * np.log10(2.0), np.nan]) == pytest.approx([0.0, 1.0, 0.0])


def test_a_lone_delta_lowers_sinr_by_its_value() -> None:
    noise, carrier = 2.0, 200.0
    interference = plan_delta_interference_w(noise_w=noise, tx_delta_db=np.nan, rx_delta_db=3.0)

    assert linear_to_db(carrier / noise) - linear_to_db(carrier / (noise + interference)) == pytest.approx(3.0)


def test_transmit_and_receive_deltas_add_their_powers() -> None:
    interference = plan_delta_interference_w(
        noise_w=np.array([1.0, 2.0]),
        tx_delta_db=np.array([10 * np.log10(2.0), np.nan]),
        rx_delta_db=np.array([10 * np.log10(3.0), np.nan]),
    )

    assert interference == pytest.approx([3.0, 0.0])


def test_combine_interference_per_source() -> None:
    computed, delta = np.array([1.0, 2.0]), np.array([10.0, 20.0])

    assert combine_interference(computed_w=computed, delta_w=delta, use_computed=True, use_delta=False).tolist() == [1.0, 2.0]
    assert combine_interference(computed_w=computed, delta_w=delta, use_computed=False, use_delta=True).tolist() == [10.0, 20.0]
    assert combine_interference(computed_w=computed, delta_w=delta, use_computed=True, use_delta=True).tolist() == [11.0, 22.0]
    assert combine_interference(computed_w=0.0, delta_w=delta, use_computed=False, use_delta=False).tolist() == [0.0, 0.0]
