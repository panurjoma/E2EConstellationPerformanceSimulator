# ICD: E2EPS Study API contract

The normative schema is [`http/openapi.json`](http/openapi.json), generated from the FastAPI app with
`make e2eps-openapi`. This page summarises it.

## Common rules

- Request body of the study endpoints: `StudyRequest {scenario, plan, time_base}`, the same JSON as the CLI files and
  the bundled examples (`frontend/public/examples/<id>/{scenario,plan,time_base}.json`). Models:
  `src/e2eps/scenario/models.py`, `src/e2eps/plan/models.py`. Unknown fields are rejected.
- Bodies are strict JSON: NaN and infinite floats (for example a KPI with no sample) are sent as `null`.
- Errors: 422 for a malformed body (FastAPI `HTTPValidationError`) or a rejected plan (`RejectedPlan`); 400
  `{detail}` for other input errors; 503 `{detail}` when the assistant agent is unavailable.
- CORS: only the frontend origins (`http://localhost:5180`, `http://127.0.0.1:5180`) by default.

## Endpoints

| Endpoint | Request | Response | Notes |
|---|---|---|---|
| `GET /health` | none | `Health {status, version}` | Liveness |
| `POST /validate` | `StudyRequest` | `ValidationReport {valid, violations, counts}` | Constraint Validator: tier 0 and 1 reject, tier 2 flags (ADR-E2EPS-033) |
| `POST /plan-view` | `StudyRequest` | `PlanView {offsets_s, nodes, entries}` | Geodetic node tracks per step, orbit rings, scheduled paths with hop descriptors (ADR-E2EPS-037) |
| `POST /run` | `StudyRequest` | `RunResponse {kpis: KpiReport, series: RunSeries}`; 422 `RejectedPlan {detail, validation}` | `KpiReport {percentiles, run, carriers, terminals, assets, validation}`; `RunSeries {offsets_s, carriers, assets}` |
| `POST /assistant` | `AssistantRequest {message, draft?}` | `AssistantReply {reply, proposal, validation, errors}` | One turn of the scenario assistant (ADR-E2EPS-042) |
| `POST /assistant/stream` | `AssistantRequest` | `application/x-ndjson` | Lines `{"type":"progress","kind":"intent\|message\|tool\|delta","text"}`, then `{"type":"reply","reply"}` or `{"type":"error","detail"}` |
| `POST /assistant/reset` | none | 204 | New assistant conversation |

## Versioning

- The API version is the E2EPS package version in `info.version`. Breaking changes to the Study Contract or the
  responses bump it and update this ICD and the frontend in the same PR.
- Target (ADR-E2EPS-045): the Study Contract is published as JSON Schema with a `schema_version` field; runs become
  asynchronous (`POST /runs` answers 202 with a run id, `GET /runs/{id}/events` streams NDJSON/SSE progress, results
  are read by run id) behind OIDC.
