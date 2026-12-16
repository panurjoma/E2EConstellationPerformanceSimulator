import json
import math

import pytest

from e2eps.kpi.report import CarrierSeries, KpiReport, kpi_report, percentile_key, record_fields
from e2eps.kpi.service import ServiceGroup, service_kpis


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
