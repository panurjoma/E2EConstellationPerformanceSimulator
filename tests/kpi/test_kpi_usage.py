from typing import Any

import numpy as np
import pytest

from e2eps.evaluator.models import TerminalPerformance
from e2eps.kpi.usage import (
    OPTICAL_PORT,
    AssetKey,
    Direction,
    Resource,
    UsageSeries,
    _add,
    _empty_optical_usage,
    _empty_usage,
    _hop_sides,
    _key,
    _optical_link_keys,
    _optical_usage,
    _rf_usage,
    asset_usage,
    capacity_of,
    carrier_masks,
    node_ports,
    optical_port,
    port_of,
)
from e2eps.plan.adaptor import EntrySchedule, PathTopology, TerminalSchedule
from e2eps.plan.models import InterferenceMode
from e2eps.scenario.adaptor import hop_link
from e2eps.scenario.models import RfAntenna, Scenario

STEPS = 4
TX, RX = Direction.TX, Direction.RX
POWER, BANDWIDTH, THROUGHPUT = Resource.POWER, Resource.BANDWIDTH, Resource.THROUGHPUT


def _path(*nodes: str, power: tuple[float, ...], rank: int = 0) -> PathTopology:
    hops = len(nodes) - 1
    return PathTopology(
        beam_id="b1",
        rank=rank,
        nodes=nodes,
        tx_power_w=np.array(power),
        tx_delta_db=np.full(hops, np.nan),
        rx_delta_db=np.full(hops, np.nan),
    )


def _schedule(carrier_id: str, *terminals: tuple[str, tuple[PathTopology, ...]], steps: list[int]) -> EntrySchedule:
    return EntrySchedule(
        carrier_id=carrier_id,
        entry_index=0,
        steps=np.array(steps),
        terminals=tuple(TerminalSchedule(terminal_id=t, share=1.0, demand_bps=1e6, paths=paths) for t, paths in terminals),
        interference_mode=InterferenceMode.DELTA_ONLY,
    )


def _performance(*, serving: list[list[int]], throughput: list[list[float]]) -> TerminalPerformance:
    shape = np.shape(serving)
    zeros = np.zeros(shape)
    return TerminalPerformance(
        serving_path=np.array(serving),
        capacity_bps=zeros,
        airtime_fraction=zeros,
        throughput_bps=np.array(throughput),
        loss_rate=zeros,
        goodput_bps=zeros,
        delay_s=zeros,
        available=np.array(serving) >= 0,
        reason=np.zeros(shape, dtype=np.int64),
        sinr_db=zeros,
        margin_db=zeros,
        modcod_index=np.zeros(shape, dtype=np.int64),
    )


@pytest.fixture
def reuse_scenario(raw_scenario: dict[str, Any]) -> Scenario:
    """Adds carrier c2 (100 MHz) and gives sat1's user antenna 500 MHz of spectrum."""
    raw_scenario["carriers"].append(raw_scenario["carriers"][0] | {"id": "c2", "bandwidth_hz": 100e6})
    sat1 = raw_scenario["nodes"][4]
    raw_scenario["nodes"][4] = sat1 | {"user_antenna": sat1["user_antenna"] | {"available_bandwidth_hz": 500e6}}
    return Scenario.model_validate(raw_scenario)


@pytest.fixture
def schedules() -> list[EntrySchedule]:
    """c1 reaches ut1 and ut2 through sat1 at steps 1-2 (ut1 has a sat2 backup); c2 reaches ut1 from ogs1 at 2-3."""
    rf = _schedule(
        "c1",
        ("ut1", (_path("gw1", "sat1", "ut1", power=(50.0, 10.0)), _path("gw1", "sat2", "ut1", power=(70.0, 5.0), rank=1))),
        ("ut2", (_path("gw1", "sat1", "ut2", power=(50.0, 20.0)),)),
        steps=[1, 2],
    )
    optical = _schedule("c2", ("ut1", (_path("ogs1", "sat1", "ut1", power=(1.0, 30.0)),)), steps=[2, 3])
    return [rf, optical]


@pytest.fixture
def performances() -> list[TerminalPerformance]:
    return [
        _performance(serving=[[0, 0], [1, 0]], throughput=[[1e9, 2e9], [3e9, 4e9]]),
        _performance(serving=[[0], [-1]], throughput=[[4e9], [0.0]]),
    ]


def test_optical_port_names_the_peer() -> None:
    assert optical_port("sat2") == "optical:sat2"


def test_port_of_hops(scenario: Scenario) -> None:
    assert port_of("sat1", link=hop_link(scenario.node("sat1"), scenario.node("ut1")), peer="ut1") == "user"
    assert port_of("gw1", link=hop_link(scenario.node("gw1"), scenario.node("sat1")), peer="sat1") == "feeder"
    assert port_of("sat1", link=hop_link(scenario.node("sat1"), scenario.node("sat2")), peer="sat2") == "optical:sat2"


def test_node_ports_of_assets_only(scenario: Scenario) -> None:
    assert node_ports(scenario.node("ut1")) == {}
    assert set(node_ports(scenario.node("sat1"))) == {"user", "feeder", OPTICAL_PORT}
    assert set(node_ports(scenario.node("gw1"))) == {"feeder"}
    assert set(node_ports(scenario.node("ogs1"))) == {OPTICAL_PORT}


def test_capacity_of_each_resource(scenario: Scenario, reuse_scenario: Scenario) -> None:
    user, reuse_user = node_ports(scenario.node("sat1"))["user"], node_ports(reuse_scenario.node("sat1"))["user"]
    assert isinstance(user, RfAntenna) and isinstance(reuse_user, RfAntenna)
    assert capacity_of(user, resource=POWER) == 200.0
    assert np.isnan(capacity_of(user, resource=BANDWIDTH))
    assert capacity_of(reuse_user, resource=BANDWIDTH) == 500e6


def test_empty_usage_lists_every_rf_antenna_at_zero(scenario: Scenario) -> None:
    usage = _empty_usage(scenario, step_count=STEPS)

    assert len(usage) == 3 + 2 * 6
    assert {key.resource for key in usage} == {POWER, BANDWIDTH}
    assert {key.node_kind for key in usage} == {"gateway", "satellite"}
    assert all(series.used.tolist() == [0.0] * STEPS for series in usage.values())


def test_hop_sides_key_and_add(scenario: Scenario) -> None:
    assert _hop_sides("gw1", "sat1") == (("gw1", TX), ("sat1", RX))
    key = _key(scenario, "sat1", port="user", direction=TX, resource=POWER)
    assert key == AssetKey(node_kind="satellite", node_id="sat1", port="user", direction=TX, resource=POWER)

    usage = {key: UsageSeries(key=key, used=np.zeros(STEPS), capacity=1.0)}
    _add(usage, key, steps=np.array([1, 3]), amount=2.0)
    _add(usage, _key(scenario, "ut1", port="user", direction=RX, resource=POWER), steps=np.array([0]), amount=9.0)
    assert usage[key].used.tolist() == [0.0, 2.0, 0.0, 2.0] and len(usage) == 1


def test_carrier_masks_per_rf_side_and_carrier(reuse_scenario: Scenario, schedules: list[EntrySchedule]) -> None:
    masks = carrier_masks(schedules, scenario=reuse_scenario, step_count=STEPS)

    assert ("sat2", "feeder", RX) not in masks
    assert ("ogs1", "optical:sat1", TX) not in masks
    assert set(masks[("sat1", "user", TX)]) == {"c1", "c2"}
    assert masks[("sat1", "user", TX)]["c2"].tolist() == [False, False, True, True]
    assert masks[("ut1", "user", RX)]["c1"].tolist() == [False, True, True, False]


def _used(
    usage: dict[AssetKey, UsageSeries], scenario: Scenario, node: str, port: str, direction: Direction, resource: Resource
) -> list[float]:
    return usage[_key(scenario, node, port=port, direction=direction, resource=resource)].used.tolist()


def test_rf_usage_from_primary_paths_counting_each_carrier_once(reuse_scenario: Scenario, schedules: list[EntrySchedule]) -> None:
    usage = _empty_usage(reuse_scenario, step_count=STEPS)
    _rf_usage(usage, schedules, scenario=reuse_scenario, step_count=STEPS)

    assert _used(usage, reuse_scenario, "gw1", "feeder", TX, POWER) == [0.0, 50.0, 50.0, 0.0]
    assert _used(usage, reuse_scenario, "sat1", "user", TX, POWER) == [0.0, 30.0, 60.0, 30.0]
    assert _used(usage, reuse_scenario, "sat1", "user", TX, BANDWIDTH) == [0.0, 250e6, 350e6, 100e6]
    assert _used(usage, reuse_scenario, "sat1", "feeder", RX, BANDWIDTH) == [0.0, 250e6, 250e6, 0.0]
    assert _used(usage, reuse_scenario, "sat2", "feeder", RX, BANDWIDTH) == [0.0] * STEPS


def test_optical_link_keys_at_both_ends(scenario: Scenario) -> None:
    tx, rx = _optical_link_keys("ogs1", "sat1", scenario=scenario)

    assert tx == AssetKey(node_kind="gateway", node_id="ogs1", port="optical:sat1", direction=TX, resource=THROUGHPUT)
    assert rx == AssetKey(node_kind="satellite", node_id="sat1", port="optical:ogs1", direction=RX, resource=THROUGHPUT)


def test_empty_optical_usage_lists_each_plan_link_against_its_data_rate(
    scenario: Scenario, schedules: list[EntrySchedule]
) -> None:
    usage: dict[AssetKey, UsageSeries] = {}
    _empty_optical_usage(usage, schedules, scenario=scenario, step_count=STEPS)

    assert set(usage) == set(_optical_link_keys("ogs1", "sat1", scenario=scenario))
    assert all(series.capacity == 10e9 and not series.used.any() for series in usage.values())


def test_optical_usage_follows_the_serving_path(
    scenario: Scenario, schedules: list[EntrySchedule], performances: list[TerminalPerformance]
) -> None:
    usage: dict[AssetKey, UsageSeries] = {}
    _empty_optical_usage(usage, schedules, scenario=scenario, step_count=STEPS)
    _optical_usage(usage, schedules, performances=performances, scenario=scenario)

    assert _used(usage, scenario, "ogs1", "optical:sat1", TX, THROUGHPUT) == [0.0, 0.0, 4e9, 0.0]
    assert _used(usage, scenario, "sat1", "optical:ogs1", RX, THROUGHPUT) == [0.0, 0.0, 4e9, 0.0]


def test_asset_usage_is_sorted_and_complete(
    reuse_scenario: Scenario, schedules: list[EntrySchedule], performances: list[TerminalPerformance]
) -> None:
    series = asset_usage(schedules, performances=performances, scenario=reuse_scenario, step_count=STEPS)

    keys = [item.key for item in series]
    assert keys == sorted(keys) and len(keys) == 15 + 2
    by_key = {item.key: item for item in series}
    assert by_key[_key(reuse_scenario, "ogs1", port="optical:sat1", direction=TX, resource=THROUGHPUT)].used[2] == 4e9
    assert by_key[_key(reuse_scenario, "sat1", port="user", direction=TX, resource=BANDWIDTH)].capacity == 500e6
    with pytest.raises(ValueError):
        asset_usage(schedules, performances=performances[:1], scenario=reuse_scenario, step_count=STEPS)
