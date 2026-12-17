import numpy as np
import pytest

from e2eps.evaluator.models import TerminalPerformance
from e2eps.pipeline.optical import (
    _flows,
    flow_throughput_bps,
    plan_optical_links,
    scale_terminals,
    serving_link_uses,
    share_optical_capacity,
)
from e2eps.plan.adaptor import EntrySchedule, PathTopology, TerminalSchedule
from e2eps.plan.models import InterferenceMode
from e2eps.scenario.models import Scenario

STEPS = 3


def _path(*nodes: str, rank: int = 0) -> PathTopology:
    hops = len(nodes) - 1
    return PathTopology(
        beam_id="b1",
        rank=rank,
        nodes=nodes,
        tx_power_w=np.ones(hops),
        tx_delta_db=np.full(hops, np.nan),
        rx_delta_db=np.full(hops, np.nan),
    )


def _schedule(carrier_id: str, *terminals: tuple[str, tuple[PathTopology, ...]], steps: list[int]) -> EntrySchedule:
    return EntrySchedule(
        carrier_id=carrier_id,
        entry_index=0,
        steps=np.array(steps),
        terminals=tuple(TerminalSchedule(terminal_id=t, share=0.5, demand_bps=1e10, paths=paths) for t, paths in terminals),
        interference_mode=InterferenceMode.DELTA_ONLY,
    )


def _performance(*, serving: list[list[int]], throughput: list[list[float]]) -> TerminalPerformance:
    shape = np.shape(serving)
    rate = np.array(throughput)
    return TerminalPerformance(
        serving_path=np.array(serving),
        capacity_bps=np.full(shape, 1e10),
        airtime_fraction=np.full(shape, 0.5),
        throughput_bps=rate,
        loss_rate=np.zeros(shape),
        goodput_bps=rate * 0.9,
        delay_s=np.full(shape, 0.01),
        available=np.array(serving) >= 0,
        reason=np.zeros(shape, dtype=np.int64),
        sinr_db=np.zeros(shape),
        margin_db=np.zeros(shape),
        modcod_index=np.zeros(shape, dtype=np.int64),
    )


@pytest.fixture
def schedules() -> list[EntrySchedule]:
    """c1 serves ut1 over ogs1 -> sat1 (backup gw1 -> sat1) at steps 0-1; c2 serves ut2 over ogs1 -> sat1 at steps 1-2."""
    c1 = _schedule("c1", ("ut1", (_path("ogs1", "sat1", "ut1"), _path("gw1", "sat1", "ut1", rank=1))), steps=[0, 1])
    c2 = _schedule("c2", ("ut2", (_path("ogs1", "sat1", "sat2", "ut2"),)), steps=[1, 2])
    return [c1, c2]


@pytest.fixture
def performances() -> list[TerminalPerformance]:
    return [
        _performance(serving=[[1], [0]], throughput=[[8e9], [8e9]]),
        _performance(serving=[[0], [0]], throughput=[[12e9], [4e9]]),
    ]


def test_plan_optical_links_lists_every_optical_hop_once(scenario: Scenario, schedules: list[EntrySchedule]) -> None:
    assert plan_optical_links(schedules, scenario=scenario) == {("ogs1", "sat1"): 10e9, ("sat1", "sat2"): 10e9}


def test_flows_enumerate_every_terminal_of_every_entry(schedules: list[EntrySchedule]) -> None:
    assert _flows(schedules) == [(0, 0), (1, 0)]


def test_serving_link_uses_follow_the_serving_path(
    schedules: list[EntrySchedule], performances: list[TerminalPerformance]
) -> None:
    uses = serving_link_uses(schedules, performances=performances, links=[("ogs1", "sat1"), ("sat1", "sat2")], step_count=STEPS)

    assert uses[:, 0].tolist() == [[False, False], [True, False], [False, False]]
    assert uses[:, 1].tolist() == [[False, False], [True, True], [True, True]]


def test_flow_throughput_is_zero_outside_the_entry(
    schedules: list[EntrySchedule], performances: list[TerminalPerformance]
) -> None:
    rate = flow_throughput_bps(schedules, performances=performances, step_count=STEPS)

    assert rate.tolist() == [[8e9, 0.0], [8e9, 12e9], [0.0, 4e9]]


def test_scale_terminals_cuts_throughput_goodput_and_airtime_only(performances: list[TerminalPerformance]) -> None:
    scaled = scale_terminals(performances[1], scale=np.array([[0.5], [1.0]]))

    assert scaled.throughput_bps.tolist() == [[6e9], [4e9]]
    assert scaled.goodput_bps == pytest.approx(np.array([[5.4e9], [3.6e9]]))
    assert scaled.airtime_fraction.tolist() == [[0.25], [0.5]]
    assert scaled.capacity_bps is performances[1].capacity_bps and scaled.delay_s is performances[1].delay_s


def test_share_optical_capacity_cuts_flows_on_an_overloaded_link(
    scenario: Scenario, schedules: list[EntrySchedule], performances: list[TerminalPerformance]
) -> None:
    shared = share_optical_capacity(schedules, performances=performances, scenario=scenario, step_count=STEPS)

    # Step 0: c1 on its RF backup. Step 1: 20 Gbit/s on the 10 Gbit/s ogs1 -> sat1 link. Step 2: 4 Gbit/s fits.
    assert shared[0].throughput_bps.tolist() == [[8e9], [4e9]]
    assert shared[1].throughput_bps.tolist() == [[6e9], [4e9]]


def test_share_optical_capacity_without_optical_links_returns_the_inputs(
    scenario: Scenario, performances: list[TerminalPerformance]
) -> None:
    rf_only = [_schedule("c1", ("ut1", (_path("gw1", "sat1", "ut1"),)), steps=[0, 1])]

    shared = share_optical_capacity(rf_only, performances=performances[:1], scenario=scenario, step_count=STEPS)

    assert shared[0] is performances[0]
