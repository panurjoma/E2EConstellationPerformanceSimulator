# ADR-E2EPS-045: Target Interfaces and Technologies of the Digital Twin

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-17 |
| Author | Pablo Hinojosa |

## Context

ADR-E2EPS-006 chose an integration style per interface, but most target connections had no concrete technology or data
format, and the external systems had none. Two choices also no longer fit the implementation: a gRPC call per step to
the Orbit Model is too chatty for numpy batches, and the demo already streams progress as NDJSON over HTTP, not
WebSocket. The cloud target must handle larger scenarios and more computation, several users, and reproducible runs.

## Decision

| Interface | Decision |
|---|---|
| Event bus and job queue | Redis Streams for run, fault and step events; a Redis-backed job queue |
| Run granularity | The Orchestrator decides per run: one job, or one job per block of steps when the window is large enough to be worth splitting (steps are independent, ADR-E2EPS-012); the Run Manager merges the block results |
| E2EPS to Orbit Model | The Orbit Model precomputes each run's ephemeris (ECEF per node and step) into the Ephemeris Cache (Parquet); workers read arrays. Replaces gRPC (ADR-E2EPS-006, 032) |
| Studies and reference data | PostgreSQL: versioned studies as JSONB documents; relational reference catalogue |
| Results | Parquet on object storage, partitioned by run, carrier and terminal, queried with DuckDB or Trino |
| Telemetry history | TimescaleDB |
| Live run progress | `POST /runs` answers 202 with a run id; `GET /runs/{id}/events` streams NDJSON/SSE, the same mechanism as the assistant. Replaces WebSocket (ADR-E2EPS-006) |
| Study Contract | JSON Schema generated from the pydantic models, with a `schema_version` field, validated by every service and the frontend |
| Emulators to E2EPS | Emulators write time-tagged delay, loss and jitter profiles per link (Parquet, Emulation Profiles); the Conditions Injector reads them per step block. No live stream, so runs stay reproducible |
| Observability | OpenTelemetry logs, metrics and traces to a Grafana-style backend; KPI dashboards stay in the workbench |
| Identity | OIDC with JWT; roles viewer, engineer and admin; studies owned by teams; per-team limit of concurrent runs in the Orchestrator (429 when reached) |
| Scenario assistant | One AI session per user and study (id stored with the study); provider behind the `AssistantAgent` port (Copilot SDK or Azure OpenAI); service credential from a secrets vault |
| Run provenance | Each run stores study version, `schema_version`, E2EPS version (git sha or image digest), ephemeris, emulation-profile and weather dataset versions with its results |

External systems:

| External system | Format and transport |
|---|---|
| Flight Dynamics | CCSDS OEM (TLE as fallback), periodic SFTP or REST pull |
| Weather & Propagation Data | ITU-R maps (static), GRIB2 forecasts and reanalysis (for example ECMWF, NOAA) |
| Spectrum & Regulatory Database | ITU SRS filings and masks, batch import into the reference catalogue |
| Network Management / Resource Planner | Operational plan export, converted into the Study Contract by an import adapter in Planning |
| Production Telemetry | Telemetry stream (Kafka or MQTT) into the Telemetry Archive |
| Identity Provider | OIDC |
| AI Provider | Copilot SDK today, behind the `AssistantAgent` port |

## Consequences

- Every connection in the C4 model now carries a technology; the cloud and Azure deployments follow (Managed Redis,
  PostgreSQL, TimescaleDB, object storage, Key Vault).
- Fewer moving parts than Kafka plus gRPC; Redis is a single point to scale and secure. Precomputing ephemeris costs
  storage but removes per-step calls. Stored impairment profiles exclude hardware in the loop.
- ADR-E2EPS-006 (gRPC to the Orbit Model, WebSocket to the frontend) and ADR-E2EPS-032 (gRPC in the target) are
  superseded on those points.

## Alternatives Not Selected

- Kafka for events and telemetry: durable and replayable, but heavier to run; kept only as an option for the
  production telemetry feed.
- gRPC with batched requests to the Orbit Model.
- Parquet for telemetry as well: slower time-range queries for twin-versus-real.
- WebSocket for live progress; a live emulator stream; one shared assistant session; FIFO queue without quotas;
  storing only the study version.

## Traceability

ADR-E2EPS-006, 009, 010, 011, 012, 032, 035, 042, 043. ICD register `docs/architecture/ICD/README.md`. C4
`docs/diagrams/specification.c4` (relationship kinds), `systems/digital_twin/model.c4` and `deployment.c4`. TDD
sections 4, 9 and 10. Issue #24.
