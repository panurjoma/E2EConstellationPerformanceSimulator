from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from pydantic import ValidationError

from e2eps.plan.models import InterferenceMode, NodePath, Plan, PlanEntry, TerminalRoute, TimeBase, seconds_since

EPOCH = datetime(2026, 1, 1, tzinfo=UTC)


def forward_path(terminal: str, *, sat: str = "sat1", gw_power: float = 50.0) -> dict[str, Any]:
    return {"nodes": ["gw1", sat, terminal], "tx_power_w": [gw_power, 10.0]}


def entry_data(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "carrier_id": "c1",
        "start_utc": EPOCH,
        "end_utc": EPOCH + timedelta(seconds=60),
        "terminals": [
            {"terminal_id": "t1", "share": 0.6, "demand_bps": 5e6},
            {"terminal_id": "t2", "share": 0.4, "demand_bps": 2e6},
        ],
        "beams": [
            {
                "beam_id": "b1",
                "routes": [
                    {"terminal_id": "t1", "paths": [forward_path("t1")]},
                    {"terminal_id": "t2", "paths": [forward_path("t2")]},
                ],
            }
        ],
    }
    return {**data, **overrides}


def test_valid_entry_defaults_to_computed_interference() -> None:
    entry = PlanEntry.model_validate(entry_data())

    assert entry.interference_mode is InterferenceMode.COMPUTED
    assert len(entry.paths()) == 2


def test_node_path_hops_and_links_follow_signal_flow() -> None:
    path = NodePath(nodes=("t1", "sat1", "gw1"), tx_power_w=(2.0, 20.0))

    assert path.hop_count == 2
    assert path.links == (("t1", "sat1"), ("sat1", "gw1"))


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"nodes": ("t1",), "tx_power_w": ()}, "at least 2"),
        ({"nodes": ("t1", "sat1", "t1"), "tx_power_w": (1.0, 1.0)}, "visit a node twice"),
        ({"nodes": ("t1", "sat1"), "tx_power_w": (1.0, 1.0)}, "tx_power_w needs one value per hop"),
        ({"nodes": ("t1", "sat1"), "tx_power_w": (0.0,)}, "greater than 0"),
        ({"nodes": ("t1", "sat1"), "tx_power_w": (1.0,), "interference": ({},)}, "one entry per node"),
        ({"nodes": ("t1", "sat1"), "tx_power_w": (1.0,), "interference": ({"rx_db": 1.0}, {})}, "first node has no rx"),
        ({"nodes": ("t1", "sat1"), "tx_power_w": (1.0,), "interference": ({}, {"tx_db": 1.0})}, "first node has no rx"),
        ({"nodes": ("t1", "sat1"), "tx_power_w": (1.0,), "interference": ({"tx_db": -1.0}, {})}, "greater than or equal"),
    ],
)
def test_invalid_paths_are_rejected(kwargs: dict[str, Any], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        NodePath(**kwargs)


def test_route_paths_must_start_or_end_at_their_terminal() -> None:
    TerminalRoute(terminal_id="t1", paths=(NodePath(nodes=("t1", "sat1", "gw1"), tx_power_w=(2.0, 20.0)),))

    with pytest.raises(ValidationError, match="must start or end at it"):
        TerminalRoute(terminal_id="t1", paths=(NodePath(nodes=("gw1", "t1", "sat1"), tx_power_w=(2.0, 20.0)),))


def _two_terminals(share: float = 0.4) -> list[dict[str, Any]]:
    return [{"terminal_id": "t1", "share": 0.6, "demand_bps": 1}, {"terminal_id": "t2", "share": share, "demand_bps": 1}]


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"end_utc": EPOCH}, "end_utc must be after"),
        ({"start_utc": "2026-01-01T00:00:00"}, "timezone"),
        ({"terminals": [{"terminal_id": "t1", "share": 0.5, "demand_bps": 1}] * 2}, "terminal_id must be unique"),
        ({"terminals": _two_terminals(share=0.5)}, "sum to at most 1"),
        ({"beams": [entry_data()["beams"][0]] * 2}, "beam_id must be unique"),
        (
            {"beams": [{"beam_id": "b1", "routes": [{"terminal_id": "t1", "paths": [forward_path("t1")]}] * 2}]},
            "routes a terminal twice",
        ),
        (
            {"beams": [{"beam_id": "b1", "routes": [{"terminal_id": "t1", "paths": [forward_path("t1")]}]}]},
            "every terminal needs a route",
        ),
        (
            {
                "beams": [
                    {
                        "beam_id": "b1",
                        "routes": [
                            {"terminal_id": "t1", "paths": [forward_path("t1")]},
                            {"terminal_id": "t2", "paths": [forward_path("t2", gw_power=40.0)]},
                        ],
                    }
                ]
            },
            "link gw1->sat1 has different tx_power_w",
        ),
        ({"interference_mode": "delta_only"}, "needs interference on every path"),
        ({"extra": 1}, "Extra inputs"),
    ],
)
def test_invalid_entries_are_rejected(overrides: dict[str, Any], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        PlanEntry.model_validate(entry_data(**overrides))


def test_delta_only_entry_with_deltas_is_valid() -> None:
    path = {**forward_path("t1"), "interference": [{"tx_db": 1.0}, {"rx_db": 2.0, "tx_db": 0.5}, {}]}
    entry = PlanEntry.model_validate(
        entry_data(
            terminals=[{"terminal_id": "t1", "share": 1.0, "demand_bps": 1}],
            beams=[{"beam_id": "b1", "routes": [{"terminal_id": "t1", "paths": [path]}]}],
            interference_mode="delta_only",
        )
    )

    sides = entry.paths()[0].interference
    assert sides is not None
    assert [(side.rx_db, side.tx_db) for side in sides] == [(None, 1.0), (2.0, 0.5), (None, None)]


def test_plan_rejects_overlapping_entries_of_one_carrier() -> None:
    second = entry_data(start_utc=EPOCH + timedelta(seconds=30), end_utc=EPOCH + timedelta(seconds=90))

    with pytest.raises(ValidationError, match="entries of carrier c1 overlap"):
        Plan.model_validate({"plan_id": "p", "design_id": "d", "entries": [entry_data(), second]})


def test_plan_accepts_back_to_back_and_other_carrier_entries() -> None:
    second = entry_data(start_utc=EPOCH + timedelta(seconds=60), end_utc=EPOCH + timedelta(seconds=120))

    plan = Plan.model_validate({"plan_id": "p", "design_id": "d", "entries": [second, entry_data(), entry_data(carrier_id="c2")]})

    assert len(plan.entries) == 3


def test_plan_round_trips_through_json() -> None:
    plan = Plan.model_validate({"plan_id": "p", "design_id": "d", "entries": [entry_data()]})

    assert Plan.model_validate_json(plan.model_dump_json()) == plan


def test_time_base_rejects_non_positive_step() -> None:
    with pytest.raises(ValidationError):
        TimeBase(epoch_utc=EPOCH, window_s=60, step_s=0)


def test_seconds_since() -> None:
    assert seconds_since(EPOCH, EPOCH + timedelta(minutes=2, milliseconds=500)) == 120.5
