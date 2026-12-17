import json
import math
from pathlib import Path

import numpy as np
import pytest

from e2eps.kpi.usage import AssetKey, Direction, Resource, UsageSeries
from e2eps.pipeline.run import SimulationResult, run_simulation
from e2eps.pipeline.series import _bool_list, _int_list, asset_step_series, finite_list, run_series
from e2eps.plan.models import Plan, TimeBase
from e2eps.scenario.models import Scenario

GOLDEN = Path(__file__).parent / "golden"


@pytest.fixture(scope="module")
def result() -> SimulationResult:
    return run_simulation(
        Plan.model_validate_json((GOLDEN / "plan.json").read_text()),
        Scenario.model_validate_json((GOLDEN / "scenario.json").read_text()),
        TimeBase.model_validate_json((GOLDEN / "time_base.json").read_text()),
    )


def test_finite_list_maps_nan_and_infinities_to_none() -> None:
    assert finite_list(np.array([1.5, np.nan, np.inf, -np.inf, 0.0])) == [1.5, None, None, None, 0.0]


def test_int_and_bool_lists_are_python_scalars() -> None:
    ints, bools = _int_list(np.array([-1, 2], dtype=np.int64)), _bool_list(np.array([True, False]))

    assert ints == [-1, 2] and all(type(value) is int for value in ints)
    assert bools == [True, False] and all(type(value) is bool for value in bools)


def test_asset_step_series_keeps_the_key_and_an_unknown_capacity_as_none() -> None:
    usage = UsageSeries(
        key=AssetKey("satellite", "sat1", "user", Direction.TX, Resource.POWER), used=np.array([1.0, np.nan]), capacity=math.nan
    )

    series = asset_step_series(usage)

    assert (series.node_id, series.port, series.direction, series.resource) == ("sat1", "user", "tx", "power")
    assert series.capacity is None
    assert series.used == [1.0, None]


def test_run_series_has_one_value_per_step_for_every_carrier_terminal_and_asset(result: SimulationResult) -> None:
    series = run_series(result)
    steps = result.offsets_s.size

    assert series.offsets_s == result.offsets_s.tolist()
    assert [carrier.carrier_id for carrier in series.carriers] == [run.carrier_id for run in result.carriers]
    assert len(series.assets) == len(result.assets)
    for carrier, run in zip(series.carriers, result.carriers, strict=True):
        assert len(carrier.entry_index) == len(carrier.throughput_bps) == steps
        assert [terminal.terminal_id for terminal in carrier.terminals] == list(run.terminal_ids)
        for terminal in carrier.terminals:
            assert len(terminal.reason) == len(terminal.sinr_db) == len(terminal.available) == steps
    assert all(len(asset.used) == steps for asset in series.assets)


def test_run_series_shows_the_golden_optical_outage_and_carrier_change(result: SimulationResult) -> None:
    carriers = {carrier.carrier_id: carrier for carrier in run_series(result).carriers}
    ut1 = next(terminal for terminal in carriers["c1"].terminals if terminal.terminal_id == "ut1")
    ut2_on_c2 = next(terminal for terminal in carriers["c2"].terminals if terminal.terminal_id == "ut2")

    assert ut1.available[:5] == [False, False, False, False, True]
    assert ut1.reason[0] == "HOP_DOWN" and ut1.sinr_db[0] is None
    assert ut1.reason[4] == "OK" and ut1.sinr_db[4] is not None
    assert ut2_on_c2.scheduled[0] is False and ut2_on_c2.reason[0] == "NOT_SCHEDULED"
    assert ut2_on_c2.sinr_db[0] is None
    assert ut2_on_c2.scheduled[-1] is True


def test_run_series_is_strict_json(result: SimulationResult) -> None:
    def reject(constant: str) -> None:
        raise ValueError(constant)

    json.loads(run_series(result).model_dump_json(), parse_constant=reject)
