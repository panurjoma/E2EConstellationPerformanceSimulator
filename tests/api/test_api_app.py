import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from starlette.requests import Request

from e2eps import __version__
from e2eps.api.app import Health, _bad_input, _rejected, create_app, json_response, strict_jsonable
from e2eps.validation.violations import PlanRejectedError, ValidationReport

GOLDEN = Path(__file__).parents[1] / "pipeline" / "golden"


def _reject_constant(constant: str) -> None:
    raise ValueError(f"non-standard JSON constant {constant}")


def _strict_json(text: str) -> Any:
    return json.loads(text, parse_constant=_reject_constant)


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app(cors_origins=["http://localhost:5180"]))


@pytest.fixture
def study() -> dict[str, Any]:
    return {name: json.loads((GOLDEN / f"{name}.json").read_text()) for name in ("scenario", "plan", "time_base")}


def test_health_reports_the_version(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__}


def test_validate_returns_the_golden_report_with_one_tier_2_flag(client: TestClient, study: dict[str, Any]) -> None:
    response = client.post("/validate", json=study)

    assert response.status_code == 200
    report = _strict_json(response.text)
    assert report["valid"] is True
    assert [violation["rule"] for violation in report["violations"]] == ["power_budget"]


def test_plan_view_returns_tracks_of_every_node_and_the_scheduled_paths(client: TestClient, study: dict[str, Any]) -> None:
    response = client.post("/plan-view", json=study)

    assert response.status_code == 200
    view = _strict_json(response.text)
    steps = len(view["offsets_s"])
    assert {node["node_id"] for node in view["nodes"]} == {node["id"] for node in study["scenario"]["nodes"]}
    assert all(len(node["lat_deg"]) == steps for node in view["nodes"])
    assert [entry["carrier_id"] for entry in view["entries"]] == [entry["carrier_id"] for entry in study["plan"]["entries"]]


def test_run_returns_kpis_and_series_as_strict_json(client: TestClient, study: dict[str, Any]) -> None:
    response = client.post("/run", json=study)

    assert response.status_code == 200
    body = _strict_json(response.text)
    assert body["kpis"]["validation"]["valid"] is True
    assert len(body["series"]["offsets_s"]) == len(body["series"]["carriers"][0]["entry_index"])


def test_run_rejects_a_plan_with_an_unknown_carrier_with_the_validation_report(client: TestClient, study: dict[str, Any]) -> None:
    study["plan"]["entries"][0]["carrier_id"] = "c9"

    response = client.post("/run", json=study)

    assert response.status_code == 422
    body = response.json()
    assert "rejected" in body["detail"]
    assert body["validation"]["valid"] is False
    assert "unknown_carrier" in body["validation"]["counts"]


def test_malformed_studies_are_rejected_by_the_schema(client: TestClient, study: dict[str, Any]) -> None:
    study["plan"]["entries"][0]["interference_mode"] = "computed"

    response = client.post("/validate", json=study)

    assert response.status_code == 422
    assert "not supported yet" in response.text


def test_cors_allows_only_the_configured_frontend_origin(client: TestClient) -> None:
    allowed = client.options("/run", headers={"Origin": "http://localhost:5180", "Access-Control-Request-Method": "POST"})
    other = client.options("/run", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})

    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5180"
    assert "access-control-allow-origin" not in other.headers


def _request() -> Request:
    return Request({"type": "http", "method": "POST", "path": "/", "headers": []})


def test_bad_input_answers_400_with_the_message() -> None:
    response = _bad_input(_request(), ValueError("window has no step"))

    assert response.status_code == 400
    assert json.loads(response.body) == {"detail": "window has no step"}


def test_rejected_answers_422_with_the_report() -> None:
    report = ValidationReport(valid=False, violations=(), counts={})

    response = _rejected(_request(), PlanRejectedError("p1", report))

    assert response.status_code == 422
    assert json.loads(response.body)["validation"] == {"valid": False, "violations": [], "counts": {}}


def test_json_response_writes_non_finite_values_as_null() -> None:
    class Value(Health):
        value: float

    response = json_response(Value(status="ok", version="v", value=float("inf")), status_code=201)

    assert response.status_code == 201
    assert _strict_json(response.body.decode())["value"] is None


def test_strict_jsonable_replaces_non_finite_floats_at_any_depth() -> None:
    value = {"a": [1.0, float("inf"), {"b": float("-inf")}], "c": (float("nan"), 2), "d": "x"}

    assert strict_jsonable(value) == {"a": [1.0, None, {"b": None}], "c": [None, 2], "d": "x"}
