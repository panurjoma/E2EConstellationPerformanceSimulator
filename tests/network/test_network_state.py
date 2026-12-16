from datetime import UTC, datetime
from typing import Any

import numpy as np
import pytest

from e2eps.evaluator.path import evaluate_path
from e2eps.link.budget import BOLTZMANN_J_PER_K, free_space_loss_db, scan_loss_db, wavelength_m
from e2eps.network.state import (
    _hop_state,
    _optical_hop,
    _rf_hop,
    _scan,
    build_entry_inputs,
    build_path_inputs,
    check_optical_deltas,
    geometry_up,
    hop_min_elevation_rad,
    interface_key,
    path_power_scale,
    rf_power_w,
    scan_reachable,
)
from e2eps.plan.adaptor import EntrySchedule, PathTopology, TerminalSchedule, step_offsets_s
from e2eps.plan.models import InterferenceMode
from e2eps.position.hops import HopGeometry
from e2eps.position.provider import keplerian_provider
from e2eps.scenario.adaptor import HopLink, link_settings, path_links
from e2eps.scenario.models import LinkClass, LinkImpairment, LinkTechnology, OpticalTerminal, RfAntenna, Scenario
from e2eps_perf.units import linear_to_db

DEG = np.pi / 180


def _path(
    *nodes: str,
    power: tuple[float, ...],
    rank: int = 0,
    tx_delta: tuple[float, ...] | None = None,
    rx_delta: tuple[float, ...] | None = None,
) -> PathTopology:
    missing = (np.nan,) * (len(nodes) - 1)
    return PathTopology(
        beam_id="b1",
        rank=rank,
        nodes=nodes,
        tx_power_w=np.array(power),
        tx_delta_db=np.array(tx_delta or missing),
        rx_delta_db=np.array(rx_delta or missing),
    )


def _schedule(*terminals: tuple[str, tuple[PathTopology, ...]], steps: list[int]) -> EntrySchedule:
    return EntrySchedule(
        carrier_id="c1",
        entry_index=0,
        steps=np.array(steps),
        terminals=tuple(
            TerminalSchedule(terminal_id=terminal, share=0.5, demand_bps=5e6, paths=paths) for terminal, paths in terminals
        ),
        interference_mode=InterferenceMode.COMPUTED,
    )


def _geometry(*, distance: float = 1_200e3, elevation: list[float], off_axis: float = 0.0, los: bool = True) -> HopGeometry:
    """Two steps with the same values on every hop except elevation, given per hop in degrees (NaN for ISLs)."""
    shape = (2, len(elevation))
    return HopGeometry(
        distance_m=np.full(shape, distance),
        elevation_rad=np.tile(np.array(elevation) * DEG, (2, 1)),
        line_of_sight=np.full(shape, los),
        tx_off_axis_rad=np.full(shape, off_axis),
        rx_off_axis_rad=np.full(shape, off_axis),
    )


def test_interface_key_separates_user_and_feeder_antennas() -> None:
    assert interface_key("sat1", link_class=LinkClass.USER_DOWNLINK) == ("sat1", "user")
    assert interface_key("sat1", link_class=LinkClass.FEEDER_DOWNLINK) == ("sat1", "feeder")


def test_rf_power_sums_primary_rf_links_per_interface(scenario: Scenario) -> None:
    schedule = _schedule(
        ("ut1", (_path("gw1", "sat1", "ut1", power=(50.0, 10.0)), _path("gw1", "sat2", "ut1", power=(70.0, 5.0), rank=1))),
        ("ut2", (_path("gw1", "sat1", "ut2", power=(50.0, 20.0)),)),
        steps=[1, 2],
    )
    optical = _schedule(("ut1", (_path("ogs1", "sat1", "ut1", power=(1.0, 30.0)),)), steps=[2])

    power = rf_power_w([schedule, optical], scenario=scenario, step_count=4)

    assert power.keys() == {("gw1", "feeder"), ("sat1", "user")}
    assert power[("gw1", "feeder")].tolist() == [0.0, 50.0, 50.0, 0.0]
    assert power[("sat1", "user")].tolist() == [0.0, 30.0, 60.0, 0.0]


def test_min_elevation_comes_from_the_ground_end(scenario: Scenario) -> None:
    ut1, sat1, sat2, gw1 = (scenario.node(node) for node in ("ut1", "sat1", "sat2", "gw1"))

    assert hop_min_elevation_rad(ut1, sat1) == pytest.approx(10 * DEG)
    assert hop_min_elevation_rad(sat1, gw1) == pytest.approx(10 * DEG)
    assert hop_min_elevation_rad(sat1, sat2) == -np.inf


def test_geometry_up_needs_line_of_sight_and_minimum_elevation() -> None:
    elevation = np.array([5.0, 20.0, np.nan, 30.0]) * DEG
    los = np.array([True, True, True, False])

    assert geometry_up(elevation, line_of_sight=los, min_elevation_rad=10 * DEG).tolist() == [False, True, True, False]


def test_scan_of_dish_and_phased_array(scenario: Scenario) -> None:
    dish = scenario.node("ut1").antenna  # type: ignore[union-attr]
    array = scenario.node("ut2").antenna  # type: ignore[union-attr]
    angles = np.array([0.0, 50.0, 70.0]) * DEG

    assert _scan(dish, off_axis_rad=angles)[0].tolist() == [0.0, 0.0, 0.0]
    assert _scan(dish, off_axis_rad=angles)[1].tolist() == [True, True, True]
    loss, reachable = _scan(array, off_axis_rad=angles)
    assert loss == pytest.approx(scan_loss_db(angles, exponent=1.2))
    assert reachable.tolist() == [True, True, False]


def test_scan_reachable_limits_phased_arrays_only(scenario: Scenario) -> None:
    dish = scenario.node("ut1").antenna  # type: ignore[union-attr]
    array = scenario.node("ut2").antenna  # type: ignore[union-attr]
    angles = np.array([10.0, 60.0, 61.0]) * DEG

    assert scan_reachable(dish, off_axis_rad=angles).tolist() == [True, True, True]
    assert scan_reachable(array, off_axis_rad=angles).tolist() == [True, True, False]


def test_rf_hop_budget_noise_and_fixed_interference(scenario: Scenario) -> None:
    satellite, terminal = scenario.node("sat1"), scenario.node("ut2")
    impairment = scenario.impairment(LinkClass.USER_DOWNLINK)
    distance = np.array([1_200e3, 1_200e3])
    off_axis = np.array([30.0, 65.0]) * DEG

    state = _rf_hop(
        satellite.user_antenna,  # type: ignore[union-attr,arg-type]
        terminal.antenna,  # type: ignore[union-attr]
        carrier=scenario.carrier("c1"),
        tx_power_w=np.array([10.0, 10.0]),
        distance_m=distance,
        tx_off_axis_rad=off_axis,
        rx_off_axis_rad=np.zeros(2),
        impairment=impairment,
    )

    fsl = free_space_loss_db(distance_m=1_200e3, wavelength_m=wavelength_m(19.5e9))
    expected_db = 10.0 + 35.0 - float(scan_loss_db(30 * DEG, exponent=1.2)) - fsl - 3.5 + 8.0
    assert linear_to_db(state.carrier_w[0]) == pytest.approx(expected_db)
    assert state.carrier_w[1] == 0.0
    assert state.up.tolist() == [True, False]
    assert state.noise_w == pytest.approx(np.full(2, BOLTZMANN_J_PER_K * 250e6 / 1.1))
    assert state.interference_w == pytest.approx(state.carrier_w / 100.0)
    assert np.isinf(state.cap_bps).all()


def test_optical_hop_is_gated_by_range_and_sensitivity(scenario: Scenario) -> None:
    terminal = scenario.node("sat1").optical_terminal  # type: ignore[union-attr]
    weak = terminal.model_copy(update={"tx_power_w": 1e-6, "data_rate_bps": 2e9})  # type: ignore[union-attr]

    state = _optical_hop(terminal, terminal, distance_m=np.array([2_000e3, 6_000e3]), impairment=LinkImpairment())  # type: ignore[arg-type]
    faint = _optical_hop(weak, terminal, distance_m=np.array([4_900e3]), impairment=LinkImpairment(atmospheric_db=30.0))  # type: ignore[arg-type]

    assert state.up.tolist() == [True, False]
    assert np.isinf(state.carrier_w).all() and (state.noise_w == 0).all() and (state.interference_w == 0).all()
    assert state.cap_bps.tolist() == [10e9, 10e9]
    assert faint.up.tolist() == [False]
    assert faint.cap_bps.tolist() == [2e9]


def test_hop_state_rejects_mixed_interfaces(scenario: Scenario) -> None:
    satellite = scenario.node("sat1")
    link = HopLink(
        link_class=LinkClass.ISL,
        technology=LinkTechnology.OPTICAL,
        tx_interface=satellite.user_antenna,  # type: ignore[union-attr,arg-type]
        rx_interface=satellite.optical_terminal,  # type: ignore[union-attr,arg-type]
    )
    assert isinstance(link.tx_interface, RfAntenna) and isinstance(link.rx_interface, OpticalTerminal)

    with pytest.raises(ValueError, match="mixes RF and optical"):
        _hop_state(
            link,
            hop=0,
            carrier=scenario.carrier("c1"),
            tx_power_w=np.ones(2),
            geometry=_geometry(elevation=[np.nan]),
            impairment=LinkImpairment(),
        )


def test_path_power_scale_per_hop_and_for_backups(scenario: Scenario) -> None:
    primary = _path("gw1", "sat1", "ut1", power=(400.0, 100.0))
    backup = _path("ogs1", "sat2", "ut1", power=(1.0, 300.0), rank=1)
    rf_power = {("gw1", "feeder"): np.array([0.0, 400.0, 1_000.0]), ("sat1", "user"): np.array([0.0, 100.0, 400.0])}

    assert path_power_scale(primary, scenario=scenario, rf_power=rf_power, steps=[1, 2]) == pytest.approx(
        np.array([[1.0, 1.0], [0.5, 0.5]])
    )
    assert path_power_scale(backup, scenario=scenario, rf_power=rf_power, steps=[1, 2]) == pytest.approx(
        np.array([[1.0, 200.0 / 300.0], [1.0, 200.0 / 300.0]])
    )


def test_build_path_inputs_for_a_transparent_rf_path(scenario: Scenario) -> None:
    path = _path("gw1", "sat1", "ut1", power=(50.0, 10.0))
    geometry = _geometry(elevation=[40.0, 5.0])

    inputs = build_path_inputs(
        path,
        scenario=scenario,
        carrier_id="c1",
        geometry=geometry,
        power_scale=np.array([[1.0, 1.0], [1.0, 0.5]]),
        offered_bps=5e6,
        interference_w=np.full((2, 2), 1e-20),
    )

    assert inputs.carrier_w.shape == (2, 2)
    assert inputs.carrier_w[1, 1] == pytest.approx(inputs.carrier_w[0, 1] / 2)
    assert inputs.hop_up.tolist() == [[True, False], [True, False]]
    assert inputs.interference_w[:, 0] == pytest.approx(np.full(2, 1e-20))
    assert inputs.interference_w[:, 1] == pytest.approx(inputs.carrier_w[:, 1] / 100.0 + 1e-20)
    assert inputs.regenerates_after.tolist() == [False, False]
    assert inputs.processing_s.tolist() == [0.0, 0.0]
    assert inputs.offered_bps.tolist() == [5e6, 5e6]
    assert inputs.node_loss == pytest.approx([0.01, 0.02, 0.0])
    assert np.isinf(inputs.capacity_cap_bps).all()


def test_build_path_inputs_regenerates_at_a_technology_change(raw_scenario: dict[str, Any]) -> None:
    raw_scenario["nodes"][4] = raw_scenario["nodes"][4] | {"processing_delay_s": 1e-3}
    scenario = Scenario.model_validate(raw_scenario)
    path = _path("ogs1", "sat1", "ut1", power=(1.0, 10.0))

    inputs = build_path_inputs(
        path,
        scenario=scenario,
        carrier_id="c1",
        geometry=_geometry(elevation=[60.0, 60.0]),
        power_scale=np.ones((2, 2)),
        offered_bps=np.array([1e6, 2e6]),
    )
    result = evaluate_path(inputs, settings=link_settings("c1", scenario=scenario))

    assert inputs.regenerates_after.tolist() == [True, False]
    assert inputs.processing_s.tolist() == [1e-3, 0.0]
    assert inputs.capacity_cap_bps[0].tolist() == [10e9, np.inf]
    assert inputs.hop_up.all()
    assert result.available.all()
    assert np.isfinite(result.sinr_db).all()


def test_build_entry_inputs_with_the_keplerian_provider(scenario: Scenario) -> None:
    offsets = step_offsets_s(window_s=86_400.0, step_s=60.0)
    steps = list(range(offsets.size))
    schedule = _schedule(
        ("ut1", (_path("gw1", "sat1", "ut1", power=(50.0, 10.0)), _path("gw1", "sat2", "ut1", power=(50.0, 10.0), rank=1))),
        ("ut2", (_path("gw1", "sat1", "ut2", power=(50.0, 10.0)),)),
        steps=steps,
    )
    provider = keplerian_provider(scenario, epoch_utc=datetime(2026, 12, 15, tzinfo=UTC))

    inputs = build_entry_inputs(
        schedule,
        scenario=scenario,
        provider=provider,
        offsets_s=offsets,
        rf_power=rf_power_w([schedule], scenario=scenario, step_count=offsets.size),
    )
    result = evaluate_path(inputs[0][0], settings=link_settings("c1", scenario=scenario))

    assert [len(paths) for paths in inputs] == [2, 1]
    assert inputs[0][0].carrier_w.shape == (offsets.size, 2)
    assert 0 < result.available.mean() < 0.2
    assert (result.sinr_db[result.available] > 0).all()


def test_check_optical_deltas_rejects_deltas_on_optical_sides(scenario: Scenario) -> None:
    nodes = ("ogs1", "sat1", "ut1")
    links = path_links(nodes, scenario=scenario)

    check_optical_deltas(_path(*nodes, power=(1.0, 1.0), tx_delta=(np.nan, 1.0), rx_delta=(np.nan, 2.0)), links=links)
    with pytest.raises(ValueError, match="ogs1->sat1 is optical"):
        check_optical_deltas(_path(*nodes, power=(1.0, 1.0), tx_delta=(0.0, np.nan)), links=links)
    with pytest.raises(ValueError, match="ogs1->sat1 is optical"):
        check_optical_deltas(_path(*nodes, power=(1.0, 1.0), rx_delta=(1.0, np.nan)), links=links)


@pytest.mark.parametrize(
    ("mode", "expected_inr"),
    [
        (InterferenceMode.COMPUTED, [0.5, 0.5]),
        (InterferenceMode.COMPUTED_PLUS_DELTA, [0.5 + 1.0, 0.5 + 2.0 + 1.0]),
        (InterferenceMode.DELTA_ONLY, [1.0, 2.0 + 1.0]),
    ],
)
def test_build_path_inputs_combines_plan_deltas_per_mode(
    raw_scenario: dict[str, Any], mode: InterferenceMode, expected_inr: list[float]
) -> None:
    raw_scenario["impairments"] = {}
    scenario = Scenario.model_validate(raw_scenario)
    path = _path("gw1", "sat1", "ut1", power=(50.0, 10.0), tx_delta=(np.nan, 10 * np.log10(3.0)), rx_delta=(3.0103, 3.0103))
    geometry = _geometry(elevation=[40.0, 40.0])

    inputs = build_path_inputs(
        path,
        scenario=scenario,
        carrier_id="c1",
        geometry=geometry,
        power_scale=np.ones((2, 2)),
        offered_bps=1e6,
        interference_mode=mode,
        interference_w=0.5 * BOLTZMANN_J_PER_K * 250e6 / 1.1,
    )

    assert inputs.interference_w[0] / inputs.noise_w[0] == pytest.approx(expected_inr, rel=1e-4)


def test_build_path_inputs_defaults_to_delta_only_and_no_deltas_add_nothing(raw_scenario: dict[str, Any]) -> None:
    raw_scenario["impairments"] = {}
    scenario = Scenario.model_validate(raw_scenario)

    inputs = build_path_inputs(
        _path("gw1", "sat1", "ut1", power=(50.0, 10.0)),
        scenario=scenario,
        carrier_id="c1",
        geometry=_geometry(elevation=[40.0, 40.0]),
        power_scale=np.ones((2, 2)),
        offered_bps=1e6,
        interference_w=0.5 * BOLTZMANN_J_PER_K * 250e6 / 1.1,
    )

    assert inputs.interference_w[0].tolist() == [0.0, 0.0]


def test_build_path_inputs_rejects_a_delta_on_an_optical_hop(scenario: Scenario) -> None:
    with pytest.raises(ValueError, match="optical and takes no interference delta"):
        build_path_inputs(
            _path("ogs1", "sat1", "ut1", power=(1.0, 10.0), rx_delta=(1.0, np.nan)),
            scenario=scenario,
            carrier_id="c1",
            geometry=_geometry(elevation=[60.0, 60.0]),
            power_scale=np.ones((2, 2)),
            offered_bps=1e6,
        )
