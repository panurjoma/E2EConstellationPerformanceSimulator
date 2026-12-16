"""FastAPI app of the E2EPS for the local demo (ADR-E2EPS-035).

Endpoints take a study (scenario, plan and time base, the same JSON as the CLI) and return pydantic models:

- ``GET /health``: liveness;
- ``POST /validate``: the Constraint Validator report (ADR-E2EPS-033);
- ``POST /plan-view``: node tracks and scheduled paths for the plan view;
- ``POST /run``: KPI report and per-step series; a rejected plan answers 422 with the validation report.

Malformed studies answer 422 (FastAPI validation); other input errors raised as ``ValueError`` answer 400. Bodies are
strict JSON: NaN and infinite values (for example a KPI with no sample) become ``null``.
"""

import json
import math
from collections.abc import Sequence
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict

from e2eps import __version__
from e2eps.api.plan_view import PlanView, plan_view
from e2eps.kpi.report import KpiReport
from e2eps.pipeline.run import run_simulation
from e2eps.pipeline.series import RunSeries, run_series
from e2eps.plan.models import Plan, TimeBase
from e2eps.scenario.models import Scenario
from e2eps.validation.validate import validate_plan
from e2eps.validation.violations import PlanRejectedError, ValidationReport

DEFAULT_CORS_ORIGINS = ("http://localhost:5180", "http://127.0.0.1:5180")


class StudyRequest(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    scenario: Scenario
    plan: Plan
    time_base: TimeBase


class RunResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    kpis: KpiReport
    series: RunSeries


class Health(BaseModel):
    status: str
    version: str


def strict_jsonable(value: Any) -> Any:
    """``value`` with every NaN or infinite float, at any depth of lists and dicts, replaced by ``None``."""
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: strict_jsonable(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [strict_jsonable(item) for item in value]
    return value


def json_response(model: BaseModel, *, status_code: int = 200) -> Response:
    """Strict JSON body of a pydantic model (NaN and infinities as ``null``)."""
    content = json.dumps(strict_jsonable(model.model_dump(mode="json")), allow_nan=False, separators=(",", ":"))
    return Response(content=content, status_code=status_code, media_type="application/json")


class RejectedPlan(BaseModel):
    detail: str
    validation: ValidationReport


def _rejected(_: Request, error: Exception) -> Response:
    assert isinstance(error, PlanRejectedError)
    return json_response(RejectedPlan(detail=str(error), validation=error.report), status_code=422)


def _bad_input(_: Request, error: Exception) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(error)})


def create_app(*, cors_origins: Sequence[str] = DEFAULT_CORS_ORIGINS) -> FastAPI:
    """App with the study endpoints; only ``cors_origins`` may call it from a browser."""
    app = FastAPI(title="E2EPS", version=__version__)
    app.add_middleware(CORSMiddleware, allow_origins=list(cors_origins), allow_methods=["GET", "POST"], allow_headers=["*"])
    app.add_exception_handler(PlanRejectedError, _rejected)
    app.add_exception_handler(ValueError, _bad_input)

    @app.get("/health")
    def health() -> Health:
        return Health(status="ok", version=__version__)

    @app.post("/validate", response_model=ValidationReport)
    def validate(study: StudyRequest) -> Response:
        return json_response(validate_plan(study.plan, study.scenario, study.time_base))

    @app.post("/plan-view", response_model=PlanView)
    def view(study: StudyRequest) -> Response:
        return json_response(plan_view(study.plan, study.scenario, study.time_base))

    @app.post("/run", response_model=RunResponse, responses={422: {"model": RejectedPlan}})
    def run(study: StudyRequest) -> Response:
        result = run_simulation(study.plan, study.scenario, study.time_base)
        return json_response(RunResponse(kpis=result.kpis, series=run_series(result)))

    return app
