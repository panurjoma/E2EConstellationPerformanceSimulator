import numpy as np
import pytest

from e2eps.evaluator.carrier import evaluate_carrier, evaluate_terminals
from e2eps.evaluator.models import PathPerformance
from e2eps.kpi.service import (
    ServiceGroup,
    _airtime_load,
    _demand_met,
    _member_satisfaction,
    _modcod_fraction,
    _served_throughput,
    concat_groups,
    service_group,
    service_kpis,
)
from e2eps_perf.diagnostics import ReasonCode

STEP_S = 10.0


def test_member_keeps_the_group_shape(group: ServiceGroup) -> None:
    member = group.member(1)

    assert member.available.shape == (4, 1) and member.bandwidth_hz.shape == (1,)
    assert member.served[:, 0].tolist() == [True, True, False, False]


def test_private_helpers(group: ServiceGroup) -> None:
    assert _served_throughput(group)[:, 0].tolist() == [10.0, 10.0, 0.0, 4.0]
    assert _demand_met(group)[:, 0].tolist() == [True, True, False, False]
    assert _modcod_fraction(group.member(0), modcod_count=3) == pytest.approx([1 / 3] * 3)
    with pytest.raises(ValueError, match="MODCOD index 2 is outside a table of 2"):
        _modcod_fraction(group.member(0), modcod_count=2)
    assert _airtime_load(group).tolist() == pytest.approx([1.0, 1.0, 0.0, 1.25])
    assert _member_satisfaction(group) == pytest.approx([0.6, 1.0])


def test_modcod_fraction_is_nan_without_served_steps(group: ServiceGroup) -> None:
    unserved = ServiceGroup(**{**group.__dict__, "available": np.zeros((4, 2), dtype=np.bool_)})

    assert np.isnan(_modcod_fraction(unserved, modcod_count=2)).all()


def test_terminal_kpis(group: ServiceGroup) -> None:
    kpis = service_kpis(group.member(0), step_s=STEP_S, q=(50.0,), modcod_count=3)

    assert kpis.available_fraction == 0.75
    assert kpis.demand_met_fraction == 0.5
    assert kpis.throughput_mean_bps == 6.0
    assert kpis.throughput_percentiles_bps.tolist() == [7.0]
    assert kpis.goodput_mean_bps == 5.5
    assert kpis.delay_mean_s == pytest.approx(0.4 / 3)
    assert kpis.delay_percentiles_s.tolist() == pytest.approx([0.1])
    assert kpis.jitter_s == pytest.approx(0.098)
    assert kpis.delay_change_mean_s == pytest.approx(0.1)
    assert kpis.capacity_mean_bps == 16.0
    assert kpis.spectral_efficiency_bps_per_hz == pytest.approx(1.6)
    assert kpis.sinr_percentiles_db.tolist() == [10.0]
    assert kpis.margin_percentiles_db.tolist() == [2.0]
    assert kpis.modcod_fraction is not None and kpis.modcod_fraction.tolist() == pytest.approx([1 / 3] * 3)
    assert (kpis.outage_count, kpis.outage_mean_s, kpis.outage_max_s, kpis.mtbo_s) == (1, 10.0, 10.0, 30.0)
    assert kpis.path_switches == 1
    assert kpis.backup_fraction == pytest.approx(1 / 3)
    assert kpis.delivered_bits == 220.0
    assert kpis.unmet_bits == 160.0
    assert kpis.demand_satisfaction == pytest.approx(0.6)
    assert kpis.loss_rate == pytest.approx(1 - 220 / 240)
    assert kpis.utilisation_mean == pytest.approx(0.75)
    assert kpis.utilisation_peak == 1.25
    assert kpis.fairness_jain == pytest.approx(1.0)


def test_carrier_kpis_pool_scheduled_terminal_steps(group: ServiceGroup) -> None:
    kpis = service_kpis(group, step_s=STEP_S, q=(50.0,))

    assert kpis.available_fraction == pytest.approx(5 / 6)
    assert kpis.demand_met_fraction == pytest.approx(4 / 6)
    assert kpis.throughput_mean_bps == 8.5
    assert kpis.outage_count == 1
    assert kpis.path_switches == 1
    assert kpis.fairness_jain == pytest.approx(1.6**2 / (2 * (0.36 + 1.0)))
    assert kpis.utilisation_mean == pytest.approx(3.25 / 3)
    assert kpis.utilisation_peak == 1.25
    assert kpis.modcod_fraction is None
    assert kpis.delivered_bits == 220.0 + 100.0


def test_optional_kpis_can_be_disabled(group: ServiceGroup) -> None:
    kpis = service_kpis(group, step_s=STEP_S, airtime=False)

    assert kpis.utilisation_mean is None and kpis.utilisation_peak is None
    assert kpis.throughput_percentiles_bps.shape == (4,)


def test_a_never_served_group_has_nan_statistics(group: ServiceGroup) -> None:
    down = ServiceGroup(**{**group.__dict__, "available": np.zeros((4, 2), dtype=np.bool_)})

    kpis = service_kpis(down, step_s=STEP_S)

    assert kpis.available_fraction == 0.0 and kpis.throughput_mean_bps == 0.0
    assert np.isnan(kpis.delay_mean_s) and np.isnan(kpis.jitter_s) and np.isnan(kpis.loss_rate)
    assert kpis.utilisation_peak is not None and np.isnan(kpis.utilisation_peak)
    assert kpis.outage_count == 1 and kpis.outage_max_s == 40.0


def test_concat_groups_joins_members(group: ServiceGroup) -> None:
    joined = concat_groups([group, group.member(0)])

    assert joined.member_count == 3 and joined.bandwidth_hz.shape == (3,)
    with pytest.raises(ValueError, match="at least one"):
        concat_groups([])
    short = ServiceGroup(**{name: value[:2] if value.ndim == 2 else value for name, value in group.__dict__.items()})
    with pytest.raises(ValueError, match="same steps"):
        concat_groups([group, short])


def test_service_group_from_terminal_performance() -> None:
    path = PathPerformance(
        sinr_db=np.array([9.0, 9.0]),
        modcod_index=np.array([3, 3]),
        margin_db=np.array([1.0, 1.0]),
        capacity_bps=np.array([100.0, 0.0]),
        base_delay_s=np.array([0.01, 0.01]),
        delay_s=np.array([0.02, 0.02]),
        loss_rate=np.zeros(2),
        available=np.array([True, False]),
        reason=np.array([ReasonCode.OK, ReasonCode.HOP_DOWN]),
    )
    performance = evaluate_terminals([evaluate_carrier([path])], share=[1.0], demand_bps=[50.0], packet_bits=1.0)

    group = service_group(performance, demand_bps=[50.0], bandwidth_hz=25.0)
    partial = service_group(performance, demand_bps=[50.0], bandwidth_hz=25.0, scheduled=[[True], [False]])

    assert group.demand_bps.shape == (2, 1) and group.scheduled.all()
    assert group.bandwidth_hz.tolist() == [25.0]
    assert service_kpis(group, step_s=1.0).available_fraction == 0.5
    assert service_kpis(partial, step_s=1.0).available_fraction == 1.0
