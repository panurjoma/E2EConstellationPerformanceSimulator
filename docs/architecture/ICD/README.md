# Interface Control Documents

An ICD is the single source of truth for an interface crossing a system boundary (for example with other Digital Twin components or Engineering teams' data). TDDs reference the ICD and never redefine the contract.

Follow the `arc-architecture/icd` conventions: one folder per interface named after the context and external system, containing:

```
<interface>/
├── README.md     # summary and details
├── ICD.md        # contract description, versioning
├── http/         # OpenAPI schema (API-first)
└── <transport>/  # other schemas (files, messages)
```

Every schema carries a version; changes go through a reviewed PR.

## Interface register

Implemented interfaces have a folder. Target interfaces are fixed in technology and format by ADR-E2EPS-045 and get a
folder when they are built. The same connections, with their status, are in the C4 views `dt_containers` and
`e2eps_components` (`docs/diagrams`).

| Interface | Between | Technology and format | Status |
|---|---|---|---|
| [E2EPS Study API](e2eps-study-api/README.md) | Frontend, Scenario Generator to E2EPS API | HTTP+JSON, NDJSON stream; OpenAPI | Implemented |
| Study files | Frontend to bundled examples | JSON files (`scenario`, `plan`, `time_base`) of the Study Contract | Implemented |
| AI Provider | Scenario Generator to GitHub Copilot | Copilot SDK (JSON-RPC), behind the `AssistantAgent` port | Implemented |
| Study Contract | Every service and the frontend | JSON Schema from the pydantic models, `schema_version` | Target |
| Run submission and progress | Frontend to API Gateway | `POST /runs` (202, run id), `GET /runs/{id}/events` NDJSON/SSE | Target |
| Studies and catalogue | Scenario & Config Manager to Data Platform | PostgreSQL (JSONB studies, relational catalogue) | Target |
| Run jobs and events | Orchestrator, E2EPS, API Gateway | Redis job queue; Redis Streams | Target |
| Ephemeris | Orbit Model to E2EPS workers | Parquet ephemeris cache (ECEF per node and step) | Target |
| Emulation profiles | Emulators to E2EPS Conditions Injector | Parquet, time-tagged delay, loss and jitter per link | Target |
| Results | E2EPS Results Publisher to readers | Parquet on object storage (DuckDB or Trino), with the run provenance record | Target |
| Telemetry history | Production Telemetry to Telemetry Archive | Kafka or MQTT stream into TimescaleDB | Target |
| Ephemeris source | Flight Dynamics to Orbit Model | CCSDS OEM (TLE fallback), SFTP or REST pull | Target |
| Weather | Weather & Propagation Data to Propagation Model | ITU-R maps, GRIB2 forecasts and reanalysis | Target |
| Spectrum | Spectrum & Regulatory Database to Reference Catalogue | ITU SRS batch import | Target |
| Customer demand and SLAs | API Gateway to Service Demand & SLA; Mission Planner reads it; SLA targets into the study through the Scenario & Config Manager | REST, JSON demand sets (SLA targets, terminals, area to serve as GeoJSON or a route with a time window), versioned (ADR-E2EPS-050) | Target |
| Operational plans | Network Management to Mission Planner | Plan export, import adapter into the Study Contract | Target |
| Identity | Users and API Gateway to Identity Provider | OIDC, JWT; roles viewer, engineer, admin; team ownership | Target |
| Observability | All services | OpenTelemetry to a Grafana-style backend | Target |
