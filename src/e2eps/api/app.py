"""FastAPI app of the E2EPS for the local demo (ADR-E2EPS-035).

Endpoints take a study (scenario, plan and time base, the same JSON as the CLI) and return pydantic models:

- ``GET /health``: liveness;
- ``POST /validate``: the Constraint Validator report (ADR-E2EPS-033);
- ``POST /plan-view``: node tracks and scheduled paths for the plan view;
- ``POST /run``: KPI report and per-step series; a rejected plan answers 422 with the validation report;
- ``POST /assistant``: scenario generator assistant turn, with the proposed study validated (ADR-E2EPS-042);
- ``POST /assistant/stream``: the same turn as NDJSON: ``progress`` steps while the agent works, then ``reply`` or
  ``error``;
- ``POST /assistant/reset``: start a new assistant conversation.

Malformed studies answer 422 (FastAPI validation); other input errors raised as ``ValueError`` answer 400. Bodies are
strict JSON: NaN and infinite values (for example a KPI with no sample) become ``null``. The assistant answers 503
when its agent is unavailable (SDK not installed, not signed in, runtime failure).
"""

import json
import math
import os
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, ConfigDict

from e2eps import __version__
from e2eps.api.plan_view import PlanView, plan_view
from e2eps.assistant.agent import AssistantAgent, AssistantUnavailableError, answer
from e2eps.assistant.copilot_agent import CopilotAssistantAgent, default_working_directory, settings_from_env
from e2eps.assistant.models import AssistantReply, AssistantRequest
from e2eps.assistant.stream import StreamEvent, answer_events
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


def ndjson_line(event: StreamEvent) -> str:
    """One strict JSON line of a streamed event."""
    return json.dumps(strict_jsonable(event), allow_nan=False, separators=(",", ":")) + "\n"


async def _ndjson(events: AsyncIterator[StreamEvent]) -> AsyncIterator[str]:
    async for event in events:
        yield ndjson_line(event)


class RejectedPlan(BaseModel):
    detail: str
    validation: ValidationReport


def _rejected(_: Request, error: Exception) -> Response:
    assert isinstance(error, PlanRejectedError)
    return json_response(RejectedPlan(detail=str(error), validation=error.report), status_code=422)


def _bad_input(_: Request, error: Exception) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(error)})


def _unavailable(_: Request, error: Exception) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(error)})


def default_assistant() -> AssistantAgent:
    """Copilot agent configured from the environment; it only loads the SDK on its first turn."""
    return CopilotAssistantAgent(settings_from_env(os.environ, default_directory=default_working_directory()))


def create_app(*, cors_origins: Sequence[str] = DEFAULT_CORS_ORIGINS, assistant: AssistantAgent | None = None) -> FastAPI:
    """App with the study endpoints; only ``cors_origins`` may call it from a browser."""
    agent = assistant if assistant is not None else default_assistant()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await agent.close()

    app = FastAPI(title="E2EPS", version=__version__, lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=list(cors_origins), allow_methods=["GET", "POST"], allow_headers=["*"])
    app.add_exception_handler(PlanRejectedError, _rejected)
    app.add_exception_handler(ValueError, _bad_input)
    app.add_exception_handler(AssistantUnavailableError, _unavailable)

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

    @app.post("/assistant", response_model=AssistantReply, responses={503: {"description": "Assistant unavailable"}})
    async def assistant_turn(request: AssistantRequest) -> Response:
        return json_response(await answer(agent, request))

    @app.post("/assistant/stream", responses={200: {"content": {"application/x-ndjson": {}}}})
    async def assistant_stream(request: AssistantRequest) -> StreamingResponse:
        return StreamingResponse(_ndjson(answer_events(agent, request)), media_type="application/x-ndjson")

    @app.post("/assistant/reset", status_code=204, responses={503: {"description": "Assistant unavailable"}})
    async def assistant_reset() -> Response:
        await agent.reset()
        return Response(status_code=204)

    return app
