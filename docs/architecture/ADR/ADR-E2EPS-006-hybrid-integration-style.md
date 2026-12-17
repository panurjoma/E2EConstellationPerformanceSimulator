# ADR-E2EPS-006: Hybrid Integration Style

| Field | Value |
|---|---|
| Status | Accepted, partly superseded by ADR-E2EPS-045 (no gRPC to the Orbit Model, NDJSON/SSE instead of WebSocket) |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

Interfaces differ in rate, volume and coupling: UI queries, long runs, per-time-step state, lifecycle notifications and large datasets.

## Decision

Choose the style per interface:

| Style | Used for |
|---|---|
| Sync REST (gRPC for internal, latency-sensitive calls) | Configuration, queries, API Gateway to services, E2EPS to Orbit Model |
| Async job queue | Orchestrator to E2EPS long runs |
| Redis Streams | High-rate time-step state and telemetry between E2EPS, emulators and the API Gateway |
| Events | Run lifecycle, fault injection, KPI ready |
| File/bulk (Parquet) | Ephemeris cache and large KPI result sets to the Data Store |
| In-process calls | Libraries and segment models inside E2EPS |
| WebSocket | API Gateway to Frontend live observability |

Cross-component contracts are defined in the ICD.

## Consequences

Each interface uses the best-fit mechanism. More technologies to run locally (Redis plus services), and contracts must be versioned.

## Alternatives Not Selected

- Single style (all REST or all events): poor fit for either streaming or queries.

## Traceability

TDD section 4; relationship kinds in `docs/diagrams/specification.c4`; ICD.
