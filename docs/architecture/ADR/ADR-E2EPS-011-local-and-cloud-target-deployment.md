# ADR-E2EPS-011: Local Implemented Deployment and Vendor-Neutral Cloud Target

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

ADR-E2EPS-003 sets local-only deployment with no Kubernetes. The Digital Twin solution architecture must also show how the twin scales, because the Ground segment includes cloud infrastructure and the heavy physics calculations are compute-limited.

## Decision

- **Implemented:** local single-host deployment with Docker Compose (unchanged, ADR-E2EPS-003). C4 deployment view `deployment_local`.
- **Target, not implemented:** a vendor-neutral cloud deployment, C4 view `deployment_cloud_target`:
  - Frontend and API Gateway on managed web hosting.
  - Scenario & Config Manager, Orchestrator, Mission Planner and Emulator Calibration as always-on control-plane containers.
  - E2EPS and Orbit Model as autoscaled batch workers, one worker per run, or per plan in Study mode B.
  - Emulators as optional containers, one instance per link.
  - Event Bus on managed Redis; Data & Results Store on a managed database plus object storage.
- Scalability comes from running independent E2EPS runs in parallel, not from distributing a single run.
- View `deployment_azure_example` maps the same target to Microsoft Azure services (Static Web Apps, API Management, Container Apps, Batch, Managed Redis, PostgreSQL, Blob Storage) as an illustration only.
- No provider is chosen. A provider-specific mapping needs a new ADR.

## Consequences

The architecture answers the scalability question without adding implementation work. The cloud view is untested; ADR-E2EPS-003 still governs what is built and run.

## Alternatives Not Selected

- Local only: leaves scalability unanswered.
- Provider-specific cloud design: locks the challenge to one vendor and adds effort without evaluation value.

## Traceability

ADR-E2EPS-003, 005, 008; TDD section 9; arc42 section 7; C4 `deployment_local`, `deployment_cloud_target`.
