# ADR-E2EPS-043: Digital Twin Architecture Refresh with Implementation Status

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-17 |
| Author | Pablo Hinojosa |

## Context

The C4 model of issues #3 and #5 described the target design only: a flat list of 19 Digital Twin components
(ADR-E2EPS-005), E2EPS components that were never built in that form (Path Binder, Run Manager with a step cache) and a
local deployment with a store, bus and orchestrator that does not exist. Since then the E2EPS core, the Constraint
Validator, the local API, the demo frontend and the scenario assistant were implemented, and some of that code sits
outside the E2EPS (geometry, link physics, the assistant). Issue #24 asks for diagrams aligned with the implementation
that still show the complete Digital Twin, including interference, historical data and the databases, for local and
cloud deployments, and for the development setup.

## Decision

- **Six subsystems and a shared contract.** The Digital Twin is split into Workbench & Platform, Physical Models,
  E2EPS, Planning, Emulation and Data Platform, plus the shared **Study Contract** (scenario, plan and time base
  pydantic models). Seven external systems: AI Provider, Production Telemetry, Flight Dynamics, Network Management /
  Resource Planner, Spectrum & Regulatory Database, Weather & Propagation Data and Identity Provider.
- **Status on every element.** Tags `#Implemented` (green), `#Partial` (amber: a simplified stand-in today, the gap
  is in the description) and `#Target` (grey, dashed border). Solid relationship kinds are implemented, dashed kinds
  are target. Each subsystem has a full view and an "as implemented" view that excludes `#Target`.
- **Implemented code placed where it belongs.** Geometry and orbits (`src/e2eps/geometry`, `position`) are the Orbit &
  Constellation Model; link budgets (`src/e2eps/link`) are the RF/Link Library; the scenario catalogue stands in for
  the Space, Ground and User models; the API, frontend and assistant are Workbench & Platform; the bundled examples
  stand in for the Scenario & Plan Repository. The E2EPS keeps the scheduler, adaptors, network state builder,
  interference deltas, evaluator, optical sharing, KPIs, validator, pipeline and CLI.
- **Path Binder dropped.** Plans carry one explicit path per terminal (ADR-E2EPS-040), so the E2EPS binds nothing;
  path choice is the Mission Planner's job with the Path Optimisation Library.
- **New Propagation & Atmosphere Model** (ITU-R P.618, P.676, P.840, scintillation) fed by weather data, called by the
  Conditions Injector. Today rain and atmosphere are fixed losses per link class.
- **Priorities of the target components** (gaps to the complete functionality):
  - P1: Propagation & Atmosphere Model; computed interference (Interference Library and Evaluator); Results Publisher
    with the Results & KPI Store; Scenario & Config Manager with the versioned repository; SLA verdict.
  - P2: Orchestrator, Event Bus & Job Queue and parallel step workers; Constraint Rules Library with spectrum, EIRP and
    PFD rules; SGP4/OEM ephemeris from Flight Dynamics with the Ephemeris Cache; Mission Planner (mode B); identity.
  - P3: emulators and their calibration; Telemetry Archive and twin-versus-real comparison; import of operational plans
    from Network Management; Spectrum & Regulatory Database feed.
- **Deployments.** `deployment_local` shows what runs today (uvicorn API and Vite dev server, Copilot runtime, GitHub
  Actions CI); `deployment_cloud_target` is vendor neutral; `deployment_azure_example` maps it to Azure services.
- **Development setup view** (`dev_setup_view`): developer, Copilot CLI with repository agents, context files
  (instructions, handoff file, ADRs, TDD), problem statement and memory, GitHub and Playwright MCP servers, repository,
  make and Docker, local environments, GitHub with CI, and the `chatgpt-codex-connector` PR reviewer.

## Consequences

- Readers see at once what exists, what is simplified and what is design only; the challenge deliverables (E2EPS
  architecture, workflow with data, DT solution architecture) come from one model.
- The status tags must be kept up to date in the same change as the code.
- ADR-E2EPS-005 (flat component list) and the Path Binder of ADR-E2EPS-012 are amended; the component responsibilities
  still hold.

## Alternatives Not Selected

- Separate "as built" and "target" models: they would drift apart.
- Only the implemented scope: hides the gaps the challenge asks to discuss.

## Traceability

ADR-E2EPS-005, 011, 012, 040, 044, 045. Views in `docs/diagrams/systems/digital_twin/views.c4` and
`systems/dev_setup/model.c4`. TDD sections 2, 5 and 9. Issue #24.
