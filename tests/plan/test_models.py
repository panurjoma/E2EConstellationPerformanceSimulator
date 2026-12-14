from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from pydantic import ValidationError

from e2eps.plan.models import InterferenceMode, NodePath, Plan, PlanEntry, TimeBase, seconds_since

EPOCH = datetime(2026, 1, 1, tzinfo=UTC)


def entry_data(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "carrier_id": "c1",
        "start_utc": EPOCH,
        "end_utc": EPOCH + timedelta(seconds=60),
        "terminals": [
            {"terminal_id": "t1", "share": 0.6, "demand_bps": 5e6},
            {"terminal_id": "t2", "share": 0.4, "demand_bps": 2e6},
        ],
        "beams": [{"beam_id": "b1", "paths": [{"nodes": ["sat1", "gw1"]}]}],
    }
    return {**data, **overrides}


def test_valid_entry_defaults_to_computed_interference() -> None:
    entry = PlanEntry.model_validate(entry_data())

    assert entry.interference_mode is InterferenceMode.COMPUTED
    assert entry.beams[0].paths[0].nodes == ("sat1", "gw1")


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"end_utc": EPOCH}, "end_utc must be after"),
        ({"start_utc": "2026-01-01T00:00:00"}, "timezone"),
        (
            {
                "terminals": [
                    {"terminal_id": "t1", "share": 0.6, "demand_bps": 1},
                    {"terminal_id": "t1", "share": 0.1, "demand_bps": 1},
                ]
            },
            "terminal_id must be unique",
        ),
        (
            {
                "terminals": [
                    {"terminal_id": "t1", "share": 0.6, "demand_bps": 1},
                    {"terminal_id": "t2", "share": 0.5, "demand_bps": 1},
                ]
            },
            "sum to at most 1",
        ),
        (
            {"beams": [{"beam_id": "b1", "paths": [{"nodes": ["s"]}]}, {"beam_id": "b1", "paths": [{"nodes": ["a", "b"]}]}]},
            "at least 2",
        ),
        (
            {"beams": [{"beam_id": "b1", "paths": [{"nodes": ["a", "b"]}]}, {"beam_id": "b1", "paths": [{"nodes": ["a", "b"]}]}]},
            "beam_id must be unique",
        ),
        ({"interference_mode": "delta_only"}, "needs interference_delta_db"),
        ({"beams": [{"beam_id": "b1", "power_w": 0, "paths": [{"nodes": ["a", "b"]}]}]}, "greater than 0"),
        ({"extra": 1}, "Extra inputs"),
    ],
)
def test_invalid_entries_are_rejected(overrides: dict[str, Any], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        PlanEntry.model_validate(entry_data(**overrides))


def test_delta_needs_one_value_per_hop() -> None:
    with pytest.raises(ValidationError, match="one value per hop"):
        NodePath(nodes=("sat1", "gw1"), interference_delta_db=(1.0,))


def test_delta_only_entry_with_deltas_is_valid() -> None:
    beams = [{"beam_id": "b1", "paths": [{"nodes": ["sat1", "gw1"], "interference_delta_db": [1.0, 2.0]}]}]

    entry = PlanEntry.model_validate(entry_data(interference_mode="delta_only", beams=beams))

    assert entry.beams[0].paths[0].interference_delta_db == (1.0, 2.0)


def test_plan_rejects_overlapping_entries_of_one_carrier() -> None:
    second = entry_data(start_utc=EPOCH + timedelta(seconds=30), end_utc=EPOCH + timedelta(seconds=90))

    with pytest.raises(ValidationError, match="entries of carrier c1 overlap"):
        Plan.model_validate({"plan_id": "p", "design_id": "d", "entries": [entry_data(), second]})


def test_plan_accepts_back_to_back_and_other_carrier_entries() -> None:
    second = entry_data(start_utc=EPOCH + timedelta(seconds=60), end_utc=EPOCH + timedelta(seconds=120))
    other = entry_data(carrier_id="c2")

    plan = Plan.model_validate({"plan_id": "p", "design_id": "d", "entries": [second, entry_data(), other]})

    assert len(plan.entries) == 3


def test_plan_round_trips_through_json() -> None:
    plan = Plan.model_validate({"plan_id": "p", "design_id": "d", "entries": [entry_data()]})

    assert Plan.model_validate_json(plan.model_dump_json()) == plan


def test_time_base_rejects_non_positive_step() -> None:
    with pytest.raises(ValidationError):
        TimeBase(epoch_utc=EPOCH, window_s=60, step_s=0)


def test_seconds_since() -> None:
    assert seconds_since(EPOCH, EPOCH + timedelta(minutes=2, milliseconds=500)) == 120.5
