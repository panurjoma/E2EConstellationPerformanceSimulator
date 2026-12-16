from typing import Any

import pytest

from e2eps.scenario.models import Scenario

DISH: dict[str, Any] = {"antenna_type": "dish", "band": "Ka", "tx_gain_dbi": 40.0, "gt_db_per_k": 14.0, "power_budget_w": 4.0}
ARRAY: dict[str, Any] = {
    "antenna_type": "phased_array",
    "band": "Ka",
    "tx_gain_dbi": 35.0,
    "gt_db_per_k": 8.0,
    "power_budget_w": 200.0,
}
GW_DISH: dict[str, Any] = {
    "antenna_type": "dish",
    "band": "Ka",
    "tx_gain_dbi": 60.0,
    "gt_db_per_k": 35.0,
    "power_budget_w": 500.0,
}
OPTICAL: dict[str, Any] = {
    "wavelength_nm": 1550.0,
    "data_rate_bps": 10e9,
    "max_range_m": 5_000e3,
    "tx_power_w": 1.0,
    "tx_gain_db": 110.0,
    "rx_gain_db": 110.0,
    "rx_sensitivity_dbm": -40.0,
    "count": 4,
}
POSITION: dict[str, Any] = {"lat_deg": 40.4, "lon_deg": -3.7}
ORBIT: dict[str, Any] = {"altitude_m": 1_050e3, "inclination_deg": 89.0, "raan_deg": 0.0, "arg_latitude_deg": 0.0}


def terminal(node_id: str = "ut1", **overrides: Any) -> dict[str, Any]:
    return {"id": node_id, "kind": "user_terminal", "subtype": "fixed_dish", "position": POSITION, "antenna": DISH} | overrides


def gateway(node_id: str = "gw1", **overrides: Any) -> dict[str, Any]:
    return {"id": node_id, "kind": "gateway", "subtype": "rf_gateway", "position": POSITION, "rf_antenna": GW_DISH} | overrides


def satellite(node_id: str = "sat1", **overrides: Any) -> dict[str, Any]:
    base = {
        "id": node_id,
        "kind": "satellite",
        "orbit": ORBIT,
        "payload": "transparent",
        "user_antenna": ARRAY,
        "feeder_antenna": GW_DISH,
        "optical_terminal": OPTICAL,
    }
    return base | overrides


def scenario_data(**overrides: Any) -> dict[str, Any]:
    base = {
        "scenario_id": "rivada-mini",
        "nodes": [
            terminal(),
            terminal("ut2", subtype="maritime_mobile", antenna=ARRAY, motion={"speed_mps": 10.0, "heading_deg": 90.0}),
            gateway(loss_rate=0.01),
            gateway("ogs1", subtype="optical_ground_station", rf_antenna=None, optical_terminal=OPTICAL),
            satellite(loss_rate=0.02),
            satellite("sat2", payload="regenerative"),
        ],
        "carriers": [
            {"id": "c1", "center_frequency_hz": 19.5e9, "bandwidth_hz": 250e6, "rolloff": 0.1, "modcod_table_id": "dvbs2x"}
        ],
        "modcod_tables": [{"id": "dvbs2x", "required_sinr_db": [-2.0, 4.0, 10.0], "bits_per_symbol": [0.5, 1.5, 3.0]}],
        "impairments": {
            "user_downlink": {"rain_db": 3.0, "atmospheric_db": 0.5, "c_over_i_db": 20.0},
            "optical_feeder_downlink": {"atmospheric_db": 2.0},
        },
    }
    return base | overrides


@pytest.fixture
def raw_scenario() -> dict[str, Any]:
    """A fresh, valid scenario as plain data, for tests that break or extend it."""
    return scenario_data()


@pytest.fixture
def scenario() -> Scenario:
    return Scenario.model_validate(scenario_data())
