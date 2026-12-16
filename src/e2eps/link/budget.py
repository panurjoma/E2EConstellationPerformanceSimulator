"""RF and optical link budgets as pure numpy functions (ADR-E2EPS-027).

RF receivers are described by G/T only, so received powers are referred to the receiver's system noise temperature:
the carrier is ``C/T`` (W/K) and the noise is ``k * Rs`` (W/K), whose ratio is Es/N0. Interference in the same units
keeps C/(N+I) exact.
"""

import numpy as np
from numpy.typing import ArrayLike

from e2eps_perf.delay import SPEED_OF_LIGHT_M_S
from e2eps_perf.units import FloatArray, _as_float_array, db_to_linear, linear_to_db

BOLTZMANN_J_PER_K = 1.380649e-23


def wavelength_m(frequency_hz: ArrayLike) -> FloatArray:
    return SPEED_OF_LIGHT_M_S / _as_float_array(frequency_hz)


def free_space_loss_db(*, distance_m: ArrayLike, wavelength_m: ArrayLike) -> FloatArray:
    """Free-space path loss ``20 log10(4 pi d / lambda)``."""
    return 20.0 * np.log10(4.0 * np.pi * _as_float_array(distance_m) / _as_float_array(wavelength_m))


def scan_loss_db(off_axis_rad: ArrayLike, *, exponent: float) -> FloatArray:
    """Phased-array scan loss ``-10 k log10(cos theta)``; ``inf`` at or beyond 90 degrees."""
    angle = np.abs(_as_float_array(off_axis_rad))
    steerable = angle < np.pi / 2.0
    return np.where(steerable, -10.0 * exponent * np.log10(np.cos(np.where(steerable, angle, 0.0))), np.inf)


def power_scale(*, allocated_w: ArrayLike, budget_w: float) -> FloatArray:
    """Factor that brings a transmitter's allocated power within its budget: ``min(1, budget / allocated)``."""
    allocated = _as_float_array(allocated_w)
    return np.where(allocated > budget_w, budget_w / np.where(allocated > 0.0, allocated, 1.0), 1.0)


def eirp_dbw(*, tx_power_w: ArrayLike, tx_gain_dbi: ArrayLike, scan_loss_db: ArrayLike = 0.0) -> FloatArray:
    return linear_to_db(tx_power_w) + _as_float_array(tx_gain_dbi) - _as_float_array(scan_loss_db)


def carrier_over_temperature_w_per_k(*, eirp_dbw: ArrayLike, loss_db: ArrayLike, gt_db_per_k: ArrayLike) -> FloatArray:
    """Received ``C/T`` in W/K: EIRP minus all losses plus the receiver's G/T."""
    return db_to_linear(_as_float_array(eirp_dbw) - _as_float_array(loss_db) + _as_float_array(gt_db_per_k))


def noise_over_temperature_w_per_k(*, symbol_rate_baud: float) -> float:
    """Noise ``N/T = k * Rs`` in W/K over the matched-filter (symbol-rate) bandwidth."""
    return BOLTZMANN_J_PER_K * symbol_rate_baud


def fixed_interference_w(carrier_w: ArrayLike, *, c_over_i_db: float | None) -> FloatArray:
    """Interference ``C / (C/I)`` of a fixed C/I in dB; zero when none is given."""
    carrier = _as_float_array(carrier_w)
    if c_over_i_db is None:
        return np.zeros_like(carrier)
    return carrier / float(db_to_linear(c_over_i_db))


def optical_received_dbm(*, tx_power_w: float, tx_gain_db: float, rx_gain_db: float, loss_db: ArrayLike) -> FloatArray:
    """Received optical power in dBm: transmit power plus both gains minus free-space, pointing and other losses."""
    return float(linear_to_db(tx_power_w * 1e3)) + tx_gain_db + rx_gain_db - _as_float_array(loss_db)
