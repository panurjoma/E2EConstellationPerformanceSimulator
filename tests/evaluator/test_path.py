import numpy as np
import pytest

from e2eps.evaluator.models import LinkSettings, PathInputs
from e2eps.evaluator.path import _bottleneck_index, evaluate_path
from e2eps_perf.diagnostics import ReasonCode
from e2eps_perf.modcod import NO_MODCOD, make_modcod_table

SETTINGS = LinkSettings(
    bandwidth_hz=36e6,
    rolloff=0.2,
    modcod_table=make_modcod_table(required_sinr_db=[-2.0, 4.0, 10.0], bits_per_symbol=[0.5, 1.5, 3.0]),
)


def _inputs(
    *,
    carrier: list[list[float]],
    regenerates: list[bool],
    hop_up: list[list[bool]] | None = None,
    fault: list[bool] | None = None,
) -> PathInputs:
    steps, hops = len(carrier), len(carrier[0])
    return PathInputs(
        carrier_w=np.array(carrier),
        noise_w=np.ones((steps, hops)),
        interference_w=np.zeros((steps, hops)),
        distance_m=np.full((steps, hops), 1200e3),
        hop_up=np.ones((steps, hops), dtype=bool) if hop_up is None else np.array(hop_up),
        regenerates_after=np.array(regenerates),
        processing_s=np.full(hops, 0.5e-3),
        offered_bps=np.full(steps, 10e6),
        fault_active=np.zeros(steps, dtype=bool) if fault is None else np.array(fault),
    )


def test_bottleneck_index_ignores_invalid_segments() -> None:
    index = np.array([[2, 0, 0]])
    valid = np.array([[True, False, False]])

    assert _bottleneck_index(index, valid).tolist() == [2]


def test_transparent_path_combines_hops_and_selects_top_modcod() -> None:
    result = evaluate_path(_inputs(carrier=[[1000.0, 1000.0]], regenerates=[False, False]), settings=SETTINGS)

    assert result.sinr_db == pytest.approx([10 * np.log10(500.0)])
    assert result.modcod_index.tolist() == [2]
    assert result.capacity_bps == pytest.approx([90e6])
    assert result.margin_db == pytest.approx([10 * np.log10(500.0) - 10.0])
    assert result.available.tolist() == [True]
    assert result.reason.tolist() == [ReasonCode.OK]


def test_regenerative_path_is_limited_by_its_worst_segment() -> None:
    result = evaluate_path(_inputs(carrier=[[1000.0, 5.0]], regenerates=[True, False]), settings=SETTINGS)

    assert result.modcod_index.tolist() == [1]
    assert result.capacity_bps == pytest.approx([45e6])
    assert result.margin_db == pytest.approx([10 * np.log10(5.0) - 4.0])


def test_hop_down_and_fault_remove_service_with_a_reason() -> None:
    result = evaluate_path(
        _inputs(
            carrier=[[1000.0, 1000.0]] * 3,
            regenerates=[False, False],
            hop_up=[[True, True], [True, False], [True, True]],
            fault=[False, False, True],
        ),
        settings=SETTINGS,
    )

    assert result.capacity_bps.tolist() == [90e6, 0.0, 0.0]
    assert result.available.tolist() == [True, False, False]
    assert result.modcod_index[1] == NO_MODCOD
    assert result.reason.tolist() == [ReasonCode.OK, ReasonCode.HOP_DOWN, ReasonCode.FAULT]


def test_delay_adds_propagation_processing_and_queueing() -> None:
    result = evaluate_path(_inputs(carrier=[[1000.0, 1000.0]], regenerates=[False, False]), settings=SETTINGS)

    propagation = 2 * 1200e3 / 299_792_458.0
    queueing = 1.0 / (90e6 / 12_000.0 - 10e6 / 12_000.0)
    assert result.base_delay_s == pytest.approx([propagation + 1e-3])
    assert result.delay_s == pytest.approx([propagation + 1e-3 + queueing])


def test_saturated_path_has_infinite_delay() -> None:
    inputs = _inputs(carrier=[[1000.0, 1000.0]], regenerates=[False, False])
    inputs = PathInputs(**{**inputs.__dict__, "offered_bps": np.array([200e6])})

    assert np.isinf(evaluate_path(inputs, settings=SETTINGS).delay_s).all()
