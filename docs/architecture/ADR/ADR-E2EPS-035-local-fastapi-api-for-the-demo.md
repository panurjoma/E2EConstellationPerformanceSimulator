# ADR-E2EPS-035: Local FastAPI API of the E2EPS for the demo frontend

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Author | Pablo Hinojosa |

## Context

Issue #18 connects the demo frontend (ADR-E2EPS-020) to the E2EPS so it can validate a plan, show it on a globe and run it to plot KPIs. The scenario, plan and time base are picked from JSON files; there is no Scenario Generator yet. The user asked for the simplest backend, in FastAPI or Django with pydantic validation, running as a local process separate from the frontend. Docker or Kubernetes deployment comes later. The target architecture routes frontend requests through the API Gateway and the Orchestrator (ADR-E2EPS-006, 008), and neither exists yet.

## Decision

- **FastAPI** (0.109.2, served by uvicorn 0.27.1), chosen over Django. It takes the existing pydantic models (`Scenario`, `Plan`, `TimeBase`, `ValidationReport`, `KpiReport`) directly as request and response bodies and generates the OpenAPI docs (`/docs`). It needs no ORM, admin or templates.
- **App factory** `create_app(*, cors_origins)` in `src/e2eps/api/app.py`. CORS allows only the local frontend origin (`http://localhost:5180` and `http://127.0.0.1:5180`) by default.
- **One request body**, `StudyRequest {scenario, plan, time_base}`, the same JSON as the CLI. The API is stateless: there are no stored studies or run IDs.
- **Endpoints:**
  - `GET /health`: status and version.
  - `POST /validate`: the Constraint Validator report (ADR-E2EPS-033).
  - `POST /plan-view`: latitude, longitude and altitude of every scenario node per step, from the in-process Keplerian provider (ADR-E2EPS-032) and `ecef_to_geodetic`. Also returns the steps and scheduled paths of each plan entry, in the order `serving_path` refers to.
  - `POST /run`: `{kpis: KpiReport, series: RunSeries}`. The series are per-step values per carrier, terminal and asset interface (`run_series`). The run is synchronous.
- **Errors:**
  - a malformed study answers 422 (FastAPI and pydantic);
  - a rejected plan (tier 0 or 1) answers 422 with `{detail, validation}`;
  - other `ValueError`s answer 400 with `{detail}`.
- **Strict JSON:** bodies are dumped by pydantic, then NaN and infinite floats are replaced by `null` (`strict_jsonable`), because browsers cannot parse `NaN` or `Infinity`.
- **Local processes:** `make e2eps-install` installs the locked dependencies in the untracked repo-local `.venv` and `make e2eps-api` runs uvicorn with auto-reload on `127.0.0.1:8000`. The frontend runs in another process (its ADR is planned in #18 PR 2).

## Consequences

- The demo frontend calls the E2EPS directly. This deviates from ADR-E2EPS-008 (Frontend, API Gateway, Orchestrator, E2EPS) for the demo only: the API plays the part of both the gateway and the orchestrator for one synchronous study. The C4 target model is unchanged and the TDD marks the deviation.
- Responses for long windows are large (one value per step per terminal) and the request blocks until the run ends. This is acceptable for demo studies; the Run Manager and Results & Metrics Publisher (#8) are the target for large runs.
- No authentication: the API binds to localhost only.
- A KPI that is NaN or infinite (for example a ratio with no sample) reaches the frontend as `null`.

## Alternatives Not Selected

- **Django or Django REST Framework:** heavier, and needs serializers next to the pydantic models.
- **Flask:** no native pydantic validation or OpenAPI.
- **Build the API Gateway and Orchestrator now:** out of scope for a demo with JSON file inputs.
- **Return only KPIs, with positions computed in the frontend:** this would duplicate the orbit and WGS-84 code in TypeScript, and the globe could drift from the evaluated geometry.

## Traceability

Related to ADR-E2EPS-006, 008, 020, 031, 032 and 033. Issue #18 (PR 1). TDD section 4 and the implementation status.
