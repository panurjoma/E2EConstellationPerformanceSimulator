# TDD: E2EPS - End-to-End Performance Simulator

Updated with every decision (see [ADR index](../ADR/README.md)). Sections follow the SCoE TDD template; unfinished sections are marked TBD.

## 1. Document Control

| Field | Value |
|---|---|
| Version | 0.3 (draft) |
| Status | Draft |
| Author | Pablo Hinojosa |
| Parent arc42 | [arc42-e2eps](../Arc42/arc42-e2eps.md) |
| Related ADRs | ADR-E2EPS-001 to 010 |

## 2. Scope and Overview

- In scope: physical modelling of the Rivada 600 constellation (orbital dynamics, dynamic RF link budgets, line-of-sight tracking, coverage geometry) to assess capacity, user throughput, availability and latency.
- Out of scope: packet-level network transport dynamics.
- C4 views: [`docs/diagrams`](../../diagrams/README.md) (`e2eps_context`, `digital_twin_containers`, `platform_flow`, `model_flow`, `solution_architecture`, `mode_a_design_validation`, `mode_b_plan_sweep`).
- Scope of this version: Digital Twin component decomposition and responsibilities (issue #3). Detailed E2EPS module design is a separate issue.
- Key decisions: see ADRs above.

### 2.1 Component Inventory (ADR-E2EPS-005)

| # | Component | Type | Responsibility | Main inputs | Main outputs |
|---|---|---|---|---|---|
| 1 | Frontend | Platform | Scenario config, demand/traffic definition, SLA targets, failure injection, emulator configuration tab, Study mode A/B and plan selection, run control, observability | User input, live telemetry | Scenario, run and fault requests |
| 2 | API Gateway | Platform | Single REST/WebSocket contract for the UI; validation; routing; telemetry streaming | UI requests, event streams | Internal calls, live telemetry |
| 3 | Scenario & Config Manager | Platform | Create and version scenarios (constellation design, demand, SLA targets per terminal class, placement, link types, mission/configuration plan, emulator profiles, faults, run parameters) | Scenario definitions | Versioned scenarios |
| 4 | Orchestrator | Platform | Queue and schedule runs, drive models, select simulation or emulation, own the clock, apply fault events; no data of its own | Run requests, scenarios | Jobs, lifecycle and fault events, clock ticks |
| 5 | Data & Results Store | Platform | Persist scenarios, ephemeris cache, intermediate state, KPI time series; serve queries and replays | Scenarios, ephemeris, KPIs | Query results |
| 6 | Orbit & Constellation Model | Model (Space) | Orbit propagation, ephemeris, visibility and handover geometry | Constellation definition, time window | Ephemeris, visibility |
| 7 | Space Segment Model | Model (Space) | Payload, beams, ISL, onboard switching, capacity limits; space link adapter | Ephemeris, demand | Space link states, capacity |
| 8 | Ground Segment Model | Model (Ground) | Gateways, feeder links, cloud/core network; ground link adapter | Gateway config, paths | Ground link states, core capacity |
| 9 | User Segment & Traffic Model | Model (User) | Terminals, geographic demand, traffic profiles, QoS; user link adapter | Demand definition | Per-terminal demand, user link states |
| 10 | E2EPS | Model | Compose models per time step; compute capacity, throughput, latency, availability | Models, libraries, clock | KPIs, time-step state |
| 11 | Gateway/Network Emulator | Emulation | Design-only. Gateway-side and core delay, loss and jitter, per link; link type from scenario | Scenario link catalogue, faults | Impairment profile per link to E2EPS |
| 12 | Terminal Emulator | Emulation | Design-only. Terminal-side delay, loss and jitter, per link; link type from scenario | Scenario link catalogue, faults | Impairment profile per link to E2EPS |
| 13 | Mission Planner & Allocation (design-only) | Platform | Generate candidate mission plans (time-tagged beam, frequency, power, gateway assignments) from design, demand and SLAs; rank plans against SLAs | Design, demand, SLAs, KPIs | Candidate plans, ranking |
| 14 | Event Bus | Infrastructure | Lifecycle, fault and KPI events; time-step state streams | Publishers | Subscribers |
| 15 | Spacecraft Segment Emulator | Emulation | Design-only. Spacecraft delay, loss and jitter (payload, ISL) in mode B, per link; link type from scenario | Scenario link catalogue, faults | Impairment profile per link to E2EPS |
| 16 | Demand & Traffic Emulator | Emulation | Design-only. Demand and traffic profiles per terminal class and region | Scenario design | Demand to Scenario & Config Manager |
| 17 | Emulator Calibration (design-only, future) | Platform | Derive emulator profiles (delay, loss, jitter per link type and segment) from production telemetry history, weighting recent data more; propose profile versions | Production telemetry history | Emulator profiles to Scenario & Config Manager |
| L1 | RF/Link Library | Library | Pure link-budget physics behind a link-type interface (RF, optical, laser) | Geometry, link parameters | Link budget, SINR, throughput |
| L2 | Path Optimisation Library | Library | Primary and alternative path selection from topology, demand and link state | Topology, demand, link state | Ranked paths |

### 2.2 Key Design Rules

- Path first: E2EPS resolves paths from positions and demand, then asks each segment's link adapter for the link budget per hop. If the primary path fails (threshold or injected fault) the alternative is used.
- Link technology is selected per segment and per run through the link-type interface, so RF, optical and laser are swappable.
- Frontend to E2EPS is never direct: Frontend, API Gateway, Orchestrator (runs a Study), then E2EPS (ADR-E2EPS-008).
- Emulator profiles are set by engineers in the Frontend emulator configuration tab before a Study and stored with the scenario. In production they would be adjusted automatically from historical telemetry, recency-weighted (ADR-E2EPS-010).
- Emulators are input feeds (demand, delay, loss, jitter), instantiated per link with the link type from the scenario (ADR-E2EPS-009).
- Libraries are pure functions with primitives/numpy arrays in and out; domain conversion lives in thin adapters.

### 2.3 Study Modes (ADR-E2EPS-008)

| | Mode A: design validation | Mode B: plan sweep |
|---|---|---|
| Question | Does the design meet the SLAs for the demand? | What is the best achievable performance for the design? |
| Plan source | Fixed or hand-authored plan in the scenario | Mission Planner & Allocation generates candidates |
| E2EPS use | One run | One run per candidate plan |
| Output | KPIs vs SLAs: pass/fail, margins | Ranked plans, design comparison |
| First implementation | Yes | Design-only |

SLA targets per terminal class are part of the scenario. Only two E2EPS modules will be implemented; all other components are diagram-only.

### 2.4 Challenge Deliverable Mapping

| Challenge deliverable | Where | Status |
|---|---|---|
| 1. E2EPS software architecture diagram | C4 L3 view of E2EPS (to be created) | TBD (next issue) |
| 2. E2EPS workflow diagram with main data exchanged | C4 dynamic views `mode_a_design_validation`, `mode_b_plan_sweep`; detailed internal workflow TBD | Partial |
| 3. Digital Twin solutions architecture diagram | C4 `solution_architecture` (detail: `digital_twin_containers`) | Done (v1) |
| 4. Implement 1-2 E2EPS modules and defend I/O | `src/e2eps` | TBD (next issue) |

## 3. UI/UX

The Frontend provides: scenario configuration, demand and traffic definition, SLA targets, failure injection, Study mode and plan selection, run control and observability dashboards. Detailed screens TBD.

## 4. API Contracts and Data Model

Integration style per interface (ADR-E2EPS-006):

| Interface | Style |
|---|---|
| Frontend to API Gateway | REST, WebSocket for live telemetry |
| API Gateway to Scenario Manager, Orchestrator, Data Store | REST |
| Orchestrator to E2EPS | Async job queue |
| E2EPS to Orbit Model | gRPC |
| E2EPS, emulators, Orchestrator, API Gateway on time-step state | Redis Streams |
| Run lifecycle, faults, KPI ready | Events |
| Ephemeris cache, KPI results to Data Store | Parquet files |
| Models and libraries inside E2EPS | In-process |

Detailed payloads TBD. Cross-system interfaces are defined in [ICD](../ICD/README.md) only.

## 5. Sequence Diagrams

Study flows: C4 dynamic views `mode_a_design_validation` and `mode_b_plan_sweep`. Simulation and emulation split: ADR-E2EPS-007. Emulation flows TBD. Use-case flows are C4 dynamic views or Mermaid sequence diagrams.

## 6. Configuration and Environment

Local Docker Compose only (ADR-E2EPS-003).

## 7. Error Handling and Resilience

TBD.

## 8. Logging, Monitoring, and Alerting

TBD (structured logs expected, per architectural principles).

## 9. Deployment and Infrastructure

- Local: `make e2eps-build`, `make e2eps-run`; diagrams via `make c4-start`.
- CI: GitHub Actions (`ci.yml`, `docs.yml`). No Kubernetes (ADR-E2EPS-003).

## 10. Security

TBD.

## 11. Testing Strategy

- pytest (unit), 80% coverage gate, private functions tested, mypy strict, Ruff (ADR-E2EPS-002).
- Run: `make e2eps-check`; single test: `make e2eps-single-test TEST="tests/test_package.py::test_name"`.

## 12. Dependencies

Python 3.11, numpy 1.26.4, pydantic 2.5.3 (pinned in `pyproject.toml`); `likec4/likec4:1.61.1` for diagrams.

## 13. Traceability

ADRs: [index](../ADR/README.md). C4: `docs/diagrams/`. Challenge: `docs/challenge/`.

## Assumptions and Open Questions for Engineering

Assumptions (to validate):
- A1. The first implementation runs simulation only; emulators are design-only.
- A2. Time-step based simulation; step size configurable per scenario.
- A3. Local single-host deployment (ADR-E2EPS-003).

Answered:
- Q10 (decision, ADR-E2EPS-010): calibration uses per-link delay, loss, jitter and throughput/availability by link type and segment, daily aggregation. Exact TM channels remain an Engineering question.
- Q11 (decision): exponentially weighted statistics with a configurable half-life (default 7 days); outliers clipped at the 1st/99th percentile and flagged.
- Q12 (decision): automatic updates create proposed profile versions; Studies use only engineer-approved versions and record the version used.
- The E2EPS consumes per-link impairment profiles, not running emulators (ADR-E2EPS-009).

Open questions (design review, to be resolved with Engineering and the architect):
- Q1. Constellation parameters (Rivada 600: shells, inclination, ISL topology, beam layout) and the source of truth for them.
- Q2. Required KPI definitions, targets and accuracy (capacity per beam or per user, availability percentile, latency end-to-end or per hop).
- Q3. Time step size and simulated duration, and acceptable run time per scenario (compute budget).
- Q4. Propagation inputs (rain, atmosphere, interference) and their data sources.
- Q5. Demand model: source of geographic demand and traffic profiles.
- Q6. Emulation: what real assets or protocols are targeted, and how real-time and simulated clocks are synchronised.
- Q7. Fault model: types, scheduling, and whether faults are deterministic or stochastic.
- Q8. Authentication and multi-user needs for the Frontend and API Gateway (local-only for now).
- Q9. Reproducibility: random seeds and scenario/code version pinning in results.
