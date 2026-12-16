import json
import math

import numpy as np
import pytest

from e2eps.kpi.report import (
    CarrierSeries,
    KpiReport,
    _asset_record,
    _pooled,
    asset_report,
    kpi_report,
    percentile_key,
    record_fields,
)
from e2eps.kpi.service import ServiceGroup, service_kpis
from e2eps.kpi.usage import AssetKey, Direction, Resource, UsageSeries


def test_percentile_key() -> None:
    assert [percentile_key(q) for q in (5.0, 99.0, 99.9)] == ["p5", "p99", "p99.9"]


def test_record_fields_convert_arrays(group: ServiceGroup) -> None:
    values = record_fields(service_kpis(group.member(0), step_s=10.0, q=(5.0, 50.0), modcod_count=3), q=(5.0, 50.0))

    assert set(values["delay_percentiles_s"]) == {"p5", "p50"}
    assert values["modcod_fraction"] == pytest.approx((1 / 3,) * 3)
    assert values["throughput_percentiles_bps"]["p50"] == 7.0


def test_kpi_report_per_terminal_carrier_and_run(group: ServiceGroup) -> None:
    carriers = [
        CarrierSeries(carrier_id="c1", terminal_ids=("t1", "t2"), group=group, modcod_count=3),
        CarrierSeries(carrier_id="c2", terminal_ids=("t3",), group=group.member(0), modcod_count=3),
    ]

    report = kpi_report(carriers, step_s=10.0)

    assert [(t.carrier_id, t.terminal_id) for t in report.terminals] == [("c1", "t1"), ("c1", "t2"), ("c2", "t3")]
    assert [c.carrier_id for c in report.carriers] == ["c1", "c2"]
    assert report.percentiles == (5.0, 50.0, 95.0, 99.0)
    assert all(t.fairness_jain is None for t in report.terminals)
    assert report.carriers[0].modcod_fraction is not None and report.carriers[0].utilisation_mean is not None
    assert report.run.modcod_fraction is None and report.run.utilisation_mean is None
    assert report.run.delivered_bits == 320.0 + 220.0
    assert math.isinf(report.terminals[1].mtbo_s)
    restored = KpiReport.model_validate_json(report.model_dump_json())
    assert restored.terminals[0].terminal_id == "t1" and math.isinf(restored.terminals[1].mtbo_s)
    dumped = report.model_dump_json()
    assert "Infinity" in dumped and '"Infinity"' not in dumped
    assert math.isinf(json.loads(dumped)["terminals"][1]["mtbo_s"])


def test_kpi_report_rejects_bad_input(group: ServiceGroup) -> None:
    with pytest.raises(ValueError, match="at least one carrier"):
        kpi_report([], step_s=1.0)
    with pytest.raises(ValueError, match="one terminal ID per member"):
        kpi_report([CarrierSeries(carrier_id="c1", terminal_ids=("t1",), group=group, modcod_count=3)], step_s=1.0)


def _power(node: str, port: str, used: list[float], *, kind: str = "satellite") -> UsageSeries:
    key = AssetKey(node_kind=kind, node_id=node, port=port, direction=Direction.TX, resource=Resource.POWER)
    return UsageSeries(key=key, used=np.array(used), capacity=4.0)


ASSETS = [
    _power("sat1", "feeder", [2.0, 2.0]),
    _power("sat1", "user", [1.0, 5.0]),
    _power("sat2", "user", [0.0, 0.0]),
    _power("gw1", "feeder", [4.0, 4.0], kind="gateway"),
]


def test_pooled_groups_series_by_level() -> None:
    groups = _pooled(ASSETS, level=lambda key: (key.node_kind,))
    assert {level: len(group) for level, group in groups.items()} == {("satellite",): 3, ("gateway",): 1}


def test_asset_record_pools_its_series() -> None:
    record = _asset_record(ASSETS[:2], node_id="sat1", port=None)

    assert (record.node_id, record.port, record.capacity) == ("sat1", None, 8.0)
    assert record.utilisation_mean == pytest.approx(10.0 / 16.0)
    assert record.over_capacity_fraction == 0.5


def test_asset_report_per_interface_node_and_fleet() -> None:
    report = asset_report(ASSETS)

    assert [(r.node_id, r.port) for r in report.interfaces] == [
        ("sat1", "feeder"),
        ("sat1", "user"),
        ("sat2", "user"),
        ("gw1", "feeder"),
    ]
    assert [(r.node_kind, r.node_id, r.capacity) for r in report.nodes] == [
        ("satellite", "sat1", 8.0),
        ("satellite", "sat2", 4.0),
        ("gateway", "gw1", 4.0),
    ]
    satellites = report.fleet[0]
    assert (satellites.node_kind, satellites.node_id, satellites.capacity) == ("satellite", None, 12.0)
    assert satellites.utilisation_peak == pytest.approx(7.0 / 12.0)
    assert satellites.over_capacity_fraction == 0.5
    assert report.fleet[1].utilisation_mean == 1.0 and report.fleet[1].over_capacity_fraction == 0.0


def test_kpi_report_includes_assets_when_given(group: ServiceGroup) -> None:
    carriers = [CarrierSeries(carrier_id="c1", terminal_ids=("t1", "t2"), group=group, modcod_count=3)]

    assert kpi_report(carriers, step_s=10.0).assets is None
    report = kpi_report(carriers, step_s=10.0, assets=ASSETS)
    assert report.assets is not None and len(report.assets.fleet) == 2
    restored = KpiReport.model_validate_json(report.model_dump_json())
    assert restored.assets == report.assets
