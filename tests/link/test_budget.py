import numpy as np
import pytest

from e2eps.link.budget import (
    BOLTZMANN_J_PER_K,
    carrier_over_temperature_w_per_k,
    eirp_dbw,
    fixed_interference_w,
    free_space_loss_db,
    noise_over_temperature_w_per_k,
    optical_received_dbm,
    power_scale,
    scan_loss_db,
    wavelength_m,
)


def test_wavelength_and_free_space_loss() -> None:
    wavelength = wavelength_m(19.5e9)

    assert wavelength == pytest.approx(0.015374, rel=1e-4)
    assert free_space_loss_db(distance_m=wavelength / (4 * np.pi), wavelength_m=wavelength) == pytest.approx(0.0)
    assert free_space_loss_db(distance_m=1_200e3, wavelength_m=wavelength) == pytest.approx(179.83, abs=0.01)
    doubled = free_space_loss_db(distance_m=[1e6, 2e6], wavelength_m=wavelength)
    assert doubled[1] - doubled[0] == pytest.approx(20 * np.log10(2))


def test_scan_loss_follows_cos_power_and_is_infinite_past_ninety_degrees() -> None:
    loss = scan_loss_db(np.deg2rad([0.0, 60.0, 90.0, 120.0]), exponent=1.2)

    assert loss[:2] == pytest.approx([0.0, -12.0 * np.log10(0.5)])
    assert np.isinf(loss[2:]).all()


def test_power_scale_only_reduces_over_budget_allocations() -> None:
    assert power_scale(allocated_w=[0.0, 50.0, 100.0, 400.0], budget_w=100.0) == pytest.approx([1.0, 1.0, 1.0, 0.25])


def test_eirp_and_carrier_over_temperature() -> None:
    assert eirp_dbw(tx_power_w=10.0, tx_gain_dbi=30.0, scan_loss_db=3.0) == pytest.approx(37.0)
    assert eirp_dbw(tx_power_w=[1.0, 100.0], tx_gain_dbi=0.0) == pytest.approx([0.0, 20.0])
    assert carrier_over_temperature_w_per_k(eirp_dbw=50.0, loss_db=200.0, gt_db_per_k=10.0) == pytest.approx(1e-14)


def test_noise_is_boltzmann_times_symbol_rate() -> None:
    assert noise_over_temperature_w_per_k(symbol_rate_baud=1e6) == pytest.approx(BOLTZMANN_J_PER_K * 1e6)


def test_fixed_interference_from_c_over_i() -> None:
    carrier = np.array([1.0, 4.0])

    assert fixed_interference_w(carrier, c_over_i_db=None).tolist() == [0.0, 0.0]
    assert fixed_interference_w(carrier, c_over_i_db=10.0) == pytest.approx([0.1, 0.4])


def test_optical_received_power_in_dbm() -> None:
    received = optical_received_dbm(tx_power_w=1.0, tx_gain_db=110.0, rx_gain_db=110.0, loss_db=[264.2, 300.0])

    assert received == pytest.approx([-14.2, -50.0])
