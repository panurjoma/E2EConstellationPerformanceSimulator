import pytest

from e2eps_perf.availability import availability_fraction, carrier_available, path_available


def test_path_available_requires_every_hop() -> None:
    result = path_available([[True, True], [True, False]])

    assert result.tolist() == [True, False]


def test_carrier_available_if_any_beam_path_is_up() -> None:
    result = carrier_available([[False, True], [False, False]])

    assert result.tolist() == [True, False]


def test_overlapping_beams_raise_carrier_availability() -> None:
    beam_a = [True, False, True, False]
    beam_b = [True, True, False, False]

    single = availability_fraction(beam_a)
    redundant = availability_fraction(carrier_available(list(zip(beam_a, beam_b, strict=True))))

    assert single == pytest.approx(0.5)
    assert redundant == pytest.approx(0.75)


def test_availability_fraction_weights_samples() -> None:
    assert availability_fraction([True, False], weights=[3.0, 1.0]) == pytest.approx(0.75)
