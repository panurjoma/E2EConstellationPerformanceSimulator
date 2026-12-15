import numpy as np
import pytest

from e2eps_perf.units import _as_float_array, db_to_linear, linear_to_db


def test_as_float_array_converts_lists_to_float64() -> None:
    result = _as_float_array([1, 2, 3])

    assert result.dtype == np.float64
    assert result.shape == (3,)


@pytest.mark.parametrize(("db", "linear"), [(0.0, 1.0), (10.0, 10.0), (3.0, 1.9952623149688795), (-10.0, 0.1)])
def test_db_to_linear_matches_reference_values(db: float, linear: float) -> None:
    assert db_to_linear(db) == pytest.approx(linear)


def test_db_to_linear_handles_infinities() -> None:
    result = db_to_linear([-np.inf, np.inf])

    assert result[0] == 0.0
    assert np.isinf(result[1])


def test_linear_to_db_round_trips() -> None:
    values_db = np.array([-30.0, 0.0, 12.5])

    assert linear_to_db(db_to_linear(values_db)) == pytest.approx(values_db)


def test_linear_to_db_zero_is_minus_inf_and_negative_is_nan(recwarn: pytest.WarningsRecorder) -> None:
    result = linear_to_db([0.0, -1.0])

    assert result[0] == -np.inf
    assert np.isnan(result[1])
    assert len(recwarn) == 0
