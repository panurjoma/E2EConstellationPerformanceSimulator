# TDD: E2EPS - End-to-End Performance Simulator

Updated with every decision (see [ADR index](../ADR/README.md)). Sections follow the SCoE TDD template; unfinished sections are marked TBD.

## 1. Document Control

| Field | Value |
|---|---|
| Version | 0.4 (draft) |
| Status | Draft |
| Author | Pablo Hinojosa |
| Parent arc42 | [arc42-e2eps](../Arc42/arc42-e2eps.md) |
| Related ADRs | ADR-E2EPS-001 to 052 |

## 2. Scope and Overview

- In scope: physical modelling of the Rivada 600 constellation (orbital dynamics, dynamic RF link budgets, line-of-sight tracking, coverage geometry) to assess capacity, user throughput, availability and latency.
- Out of scope: packet-level network transport dynamics.
- C4 views ([`docs/diagrams`](../../diagrams/README.md), ADR-E2EPS-043): landscape `index`; Digital Twin `dt_context`, `dt_subsystems`, `dt_containers`, `dt_containers_implemented`; E2EPS `e2eps_components`, `e2eps_components_implemented`; dynamic `e2eps_run_implemented`, `e2eps_run_target`, `uc_build_study`, `uc_validate_plan_view`, `uc_run_kpis`, `mode_a_design_validation`, `mode_b_plan_sweep`, `twin_vs_real`; deployment `deployment_local`, `deployment_cloud_target`, `deployment_azure_example`; `dev_setup_view`. Every element is tagged implemented, partial or target; solid lines are implemented, dashed lines target.
- SysML views (ADR-E2EPS-044): block definition, internal block (ports and item flows), run activity and requirements diagrams in `docs/diagrams/sysml/`, rendered with `make sysml-build`.
- Scope of this version: Digital Twin component decomposition and responsibilities (issue #3). Detailed E2EPS module design is a separate issue.
- E2EPS internals (C3, issue #5): 8 components and 2 internal libraries, see ADR-E2EPS-012 and view `e2eps_components`. Time steps are independent and stateless; power or onboard-state degradation is not modelled.
- Key decisions: see ADRs above. Implementation of the Performance Library: [plan](e2eps-perf-library-implementation-plan.md), ADR-E2EPS-019.

### 2.0 Subsystems and Implementation Status (ADR-E2EPS-043)

| Subsystem | Implemented | Partial (stand-in today) | Target |
|---|---|---|---|
| Study Contract | Scenario, plan, time base pydantic models | | JSON Schema with `schema_version` (ADR-E2EPS-045) |
| Workbench & Platform | Frontend (Study builder, plan view, KPI dashboards), Scenario Generator assistant | API Gateway (local FastAPI, no auth), Observability (KPI tab) | Scenario & Config Manager, Orchestrator |
| Physical Models | RF/Link Library | Orbit & Constellation Model (circular orbits), Space, Ground and User models (scenario catalogue) | Propagation & Atmosphere Model, Interference Library |
| E2EPS | CLI, Plan Scheduler, Scenario Adaptor, Position Adapter, Network State Builder, Optical Sharing, KPI Aggregator, e2eps-perf | Run Manager (sequential), Constraint Validator (demo rules), Interference Evaluator (plan deltas), Performance Evaluator (no SLA verdict) | Conditions Injector, Results Publisher |
| Planning | | Constraint Rules Library (inside the validator) | Service Demand & SLA (ADR-E2EPS-050), Mission Planner, Path Optimisation Library |
| Emulation | | | Gateway, Terminal, Spacecraft and Demand emulators, Emulator Calibration |
| Data Platform | | Scenario & Plan Repository (bundled examples) | Reference Catalogue, Results & KPI Store, Ephemeris Cache, Emulation Profiles, Telemetry Archive, Event Bus & Job Queue |

The Path Binder of ADR-E2EPS-012 is dropped: plans carry one explicit path per terminal (ADR-E2EPS-040). Priorities of
the target components (P1 to P3) are in ADR-E2EPS-043. The inventory below is the original component list of
ADR-E2EPS-005; responsibilities still hold.

### 2.1 Component Inventory (ADR-E2EPS-005)

| # | Component | Type | Responsibility | Main inputs | Main outputs |
|---|---|---|---|---|---|
| 1 | Frontend | Platform | Scenario config, demand/traffic definition, SLA targets, failure injection, emulator configuration tab, Study mode A/B and plan selection, run control, observability | User input, live telemetry | Scenario, run and fault requests |
| 2 | API Gateway | Platform | Single REST contract for the UI, NDJSON/SSE run progress (ADR-E2EPS-045); validation; routing; telemetry streaming | UI requests, event streams | Internal calls, live telemetry |
| 3 | Scenario & Config Manager | Platform | Create and version scenarios (constellation design, demand, SLA targets per terminal class, placement, link types, mission/configuration plan, emulator profiles, faults, run parameters) | Scenario definitions | Versioned scenarios |
| 4 | Orchestrator | Platform | Queue and schedule runs, drive models, select simulation or emulation, apply fault events, supply the run time base (ADR-E2EPS-018); no data of its own | Run requests, scenarios | Jobs, lifecycle and fault events, clock ticks |
| 5 | Data & Results Store | Platform | Persist scenarios, ephemeris cache, intermediate state, KPI time series; serve queries and replays | Scenarios, ephemeris, KPIs | Query results |
| 6 | Orbit & Constellation Model | Model (Space) | Orbit propagation, ephemeris, visibility and handover geometry | Constellation definition, time window | Ephemeris, visibility |
| 7 | Space Segment Model | Model (Space) | Payload, beams, ISL, onboard switching, capacity limits; space link adapter | Ephemeris, demand | Space link states, capacity |
| 8 | Ground Segment Model | Model (Ground) | Gateways, feeder links, cloud/core network; ground link adapter | Gateway config, paths | Ground link states, core capacity |
| 9 | User Segment & Traffic Model | Model (User) | Terminals, geographic demand, traffic profiles, QoS; user link adapter | Demand definition | Per-terminal demand, user link states |
| 10 | E2EPS | Model | Compose models per time step; compute capacity, throughput, latency, availability | Models, libraries, clock | KPIs, time-step state |
| 11 | Gateway/Network Emulator | Emulation | Design-only. Gateway-side and core delay, loss and jitter, per link; link type from scenario | Scenario link catalogue, faults | Impairment profile per link to E2EPS |
| 12 | Terminal Emulator | Emulation | Design-only. Terminal-side delay, loss and jitter, per link; link type from scenario | Scenario link catalogue, faults | Impairment profile per link to E2EPS |
| 13 | Mission Planner & Allocation (design-only) | Platform | Generate candidate mission plans (time-tagged beam, frequency, power, gateway assignments) from the design and the demand sets of Service Demand & SLA; rank plans against SLAs | Design, demand sets, SLAs, KPIs | Candidate plans, ranking |
| 14 | Event Bus | Infrastructure | Lifecycle, fault and KPI events; time-step state streams | Publishers | Subscribers |
| 15 | Spacecraft Segment Emulator | Emulation | Design-only. Spacecraft delay, loss and jitter (payload, ISL) in mode B, per link; link type from scenario | Scenario link catalogue, faults | Impairment profile per link to E2EPS |
| 16 | Demand & Traffic Emulator | Emulation | Design-only. Demand and traffic profiles per terminal class and region | Scenario design | Demand to Scenario & Config Manager |
| 17 | Emulator Calibration (design-only, future) | Platform | Derive emulator profiles (delay, loss, jitter per link type and segment) from production telemetry history, weighting recent data more; propose profile versions | Production telemetry history | Emulator profiles to Scenario & Config Manager |
| 20 | Service Demand & SLA (design-only, ADR-E2EPS-050) | Planning | Capture and version customer needs as demand sets: SLA targets (committed and peak throughput, availability, latency), terminal types and counts, area to serve (site, region, or route and time window for mobile terminals); input to the Mission Planner; SLA targets into the study | Customer requests from the Workbench | Versioned demand sets, SLA targets |
| L1 | RF/Link Library | Library | Pure link-budget physics behind a link-type interface (RF, optical, laser) | Geometry, link parameters | Link budget, SINR, throughput |
| L2 | Path Optimisation Library | Library (Mission Planner, ADR-E2EPS-015) | Candidate path selection from topology, demand and link state; used to write paths into plans | Topology, demand, link state | Ordered node paths |
| 19 | Constraint Rules Library | Library (shared) | Hard-constraint rules (spectrum, capability, payload, power, geometry, structure); used by the Scenario Manager, Mission Planner and E2EPS (ADR-E2EPS-014) | Plan, constraint catalogue, geometry, power | Violations |
| 18 | Observability & Dashboards (design-only) | Platform | Heatmaps and dashboards per link and per geographic area, embedded in the Frontend | Per-link and per-area metrics | Dashboards |

### 2.2 Key Design Rules

- Paths come from the plan: each terminal of an entry has one explicit path of ordered ground and space nodes (ADR-E2EPS-040). The E2EPS evaluates that path as given, with the link budget per hop; there is no binding and no backup path, so a terminal is unavailable when a node or link of its path fails.
- Link technology is selected per segment and per run through the link-type interface, so RF, optical and laser are swappable.
- Frontend to E2EPS is never direct in the target: Frontend, API Gateway, Orchestrator (runs a Study), then E2EPS (ADR-E2EPS-008). Demo deviation: the demo frontend calls the local E2EPS API directly, which stands in for both for one synchronous study (ADR-E2EPS-035).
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
| 1. E2EPS software architecture diagram | C4 L3 views `e2eps_components` and `e2eps_components_implemented`; SysML BDD and IBD (ADR-E2EPS-043, 044) | Done |
| 2. E2EPS workflow diagram with main data exchanged | C4 dynamic views `e2eps_run_implemented` (real function and type names), `e2eps_run_target`, `uc_*`, `mode_a_design_validation`, `mode_b_plan_sweep`; SysML run activity; Mermaid in [`e2eps-workflows.md`](../../diagrams/e2eps-workflows.md) | Done |
| 3. Digital Twin solutions architecture diagram | C4 `index`, `dt_context`, `dt_subsystems`, `dt_containers` with status; deployments; interfaces in the [ICD register](../ICD/README.md) (ADR-E2EPS-045) | Done |
| 4. Implement 1-2 E2EPS modules and defend I/O | `src/e2eps`: core pipeline, Constraint Validator, API; module I/O in section 4.1; API contract in the [Study API ICD](../ICD/e2eps-study-api/README.md) | Done |
| 5. Questions for Engineering and assumptions | [Assumptions and Open Questions for Engineering](#assumptions-and-open-questions-for-engineering) | Done |
| 6. Source code and executable in a ZIP with git history | `make submission-zip`: `SUBMISSION.md` with the GitHub link, `delivery/`, `session/` and a clean clone with `.git` (ADR-E2EPS-046, 052) | Done |
| 7. AI workflow, decisions, prompts and token minimisation | [`docs/development/`](../../development/README.md): setup, agents, working loop, token saving and [prompt log](../../development/prompt-log.md) and [session report](../../development/session-report.md) with tokens and AI credits (ADR-E2EPS-046, 052); decisions in the ADRs | Done |
| 8. Presentation of the solution | [`docs/presentation/`](../../presentation/README.md): a single-file HTML deck of 33 scenes covering items 1 to 7, the demo, limitations and future improvements (ADR-E2EPS-047); for the 30-minute talk, the simplified [`docs/delivery/`](../../delivery/README.md) package: seven simple diagrams (the cloud deployment also mapped to Azure and AWS, ADR-E2EPS-051), a 14-slide unbranded deck and a run sheet (ADR-E2EPS-049) | Done |

## 3. UI/UX

The Frontend provides: scenario configuration, demand and traffic definition, SLA targets, failure injection, Study mode and plan selection, run control and observability dashboards. Implemented in the demo (ADR-E2EPS-035 to 042): Study builder with the scenario assistant, plan view (globe and timeline) and KPI dashboards; the target screens for Study mode, plan selection and failure injection are not built.

Demo frontend (ADR-E2EPS-036): React, Vite and TypeScript in `frontend/`, with Plotly for the globe and the charts, calling the local API (ADR-E2EPS-035). Branding: a satellite favicon, header logo and tab icons.
- Tab **Study builder** (implemented, ADR-E2EPS-041), leftmost: edits a RAM deep copy of a reference study (a bundled example or the session study), with a debounced `/validate` after each edit; sections for the time base and carriers, plan entries with per-terminal routes (node dropdowns limited to valid kinds per position, a transmit power per hop), assets (add, remove, rename, subtype, RF and optical capabilities), the constellation (a Walker generator replacing every satellite, and per-satellite orbits) and raw JSON; **Apply** sends the draft to the shared session, **Download** saves the files, **Reset** returns to the reference. A **Scenario assistant** panel (ADR-E2EPS-042) talks to a Copilot agent behind the API: the message goes with the current draft, the reply shows a proposal summary (valid, warnings, rejected, does not parse), **Load into builder** sets the proposal as the draft (keeping the reference) and **New conversation** resets the session. While the agent works, the panel streams its steps (intent, files read, searches, validations, messages) and the tail of the text being written; a finished turn keeps its steps in a collapsible list.
- Tab **Scenario and plan** (implemented, a viewer):
  - load the scenario, plan and time base JSON files, or a bundled example study (Constellation: 24 satellites and 4 carriers; Basic: the golden study; Caribbean cruise: 30 satellites, 5 carriers, carrier c5 from the Miami gateway to a moving cruise ship over sat51);
  - **Validate** lists rejections and flags;
  - **Show plan view** draws a globe.gl 3D globe (ADR-E2EPS-037), or a Plotly flat map, with satellite icons at altitude and their orbit rings, gateways and terminals; RF hops are a spread beam to a footprint, optical hops (ISLs included) a single laser line, one path per terminal (ADR-E2EPS-040); toggles show all satellites or only those in use at the step, and hide the orbits;
  - selecting a carrier draws it in red and hides the others on the globe and flat map (ADR-E2EPS-040); the panel tabs show the carrier configuration and plan entries, the Links per hop (technology, spectrum and interfaces) and the Constellation by orbital plane;
  - a step control replays the window (1 step per second divided by the speed).
- All tabs share one study session held by the App (ADR-E2EPS-038) and stay mounted, so each keeps its view state (ADR-E2EPS-040): the loaded files, validation report, plan view, run result and playback step survive tab switches; loading new files clears the results.
- Tab **KPI dashboards** (implemented, ADR-E2EPS-038):
  - **Run** posts the study to `/run`; a rejected plan shows its report, an accepted run its validation flags;
  - a scope multi-select (whole run, carriers, terminals; also by clicking rows of the carrier and terminal tables) drives KPI cards grouped as service, throughput, link, latency, outages and resources for one scope, and a comparison table for several (ADR-E2EPS-040);
  - time series of throughput, goodput and demand, a service reason timeline, and SINR, margin and delay per terminal, each with a marker at the shared step and a step control;
  - charts overlay the selected scopes with a shared palette;
  - the MODCOD distribution of a carrier or terminal, labelled from the scenario table;
  - asset utilisation per resource: mean and peak bars per loaded interface against the capacity line, a heatmap of interfaces over steps, and the selected interfaces' use against their capacity lines, in MHz where no bandwidth capacity is declared (ADR-E2EPS-040).

## 4. API Contracts and Data Model

Integration style per interface (ADR-E2EPS-006):

| Interface | Style |
|---|---|
| Frontend to API Gateway | REST; runs via `POST /runs` (202) and `GET /runs/{id}/events` NDJSON/SSE (ADR-E2EPS-045) |
| API Gateway to Scenario Manager, Orchestrator | REST |
| Orchestrator to E2EPS | Redis job queue: one job per run, or per block of steps when worth splitting (ADR-E2EPS-045) |
| E2EPS to Orbit Model | Precomputed Parquet ephemeris cache in the target (ADR-E2EPS-045); in-process `keplerian_provider` for the demo (ADR-E2EPS-032) |
| Demo frontend to E2EPS API | REST (FastAPI, local process), demo only (ADR-E2EPS-035); contract in the [Study API ICD](../ICD/e2eps-study-api/README.md) |
| Run lifecycle, faults, step state, KPI ready | Redis Streams |
| Studies and reference catalogue | PostgreSQL (JSONB, relational) |
| Results, ephemeris, emulation profiles | Parquet on object storage (DuckDB or Trino) |
| Telemetry history | TimescaleDB |
| Models and libraries inside E2EPS | In-process |

All target interfaces and external formats: [ICD register](../ICD/README.md).

### 4.1 Module Interfaces (implemented)

Pure functions; per-call data in, results out, no state between calls. Arrays are numpy over the steps of an entry.

| Module | Function | Inputs | Outputs |
|---|---|---|---|
| Plan Scheduler `plan/adaptor.py` | `schedule_plan(plan, *, time_base)` | `Plan`, `TimeBase` | `list[EntrySchedule]`: steps, terminals, paths, hop power per entry |
| Position Adapter `position/provider.py` | `PositionProvider(node_ids, *, offsets_s)`, `keplerian_provider(scenario, *, epoch_utc)` | node ids, step offsets | `NodeStates`: ECEF positions, boresights, ground mask |
| Network State Builder `network/state.py` | `build_entry_inputs(schedule, *, scenario, provider, offsets_s, rf_power)` | `EntrySchedule`, scenario, positions, RF power per antenna | `tuple[PathInputs, ...]`: per-hop carrier, noise and interference power, distance, regeneration mask |
| Performance Evaluator `evaluator/path.py`, `pipeline/run.py` | `evaluate_path(inputs, *, settings)`, `evaluate_entry(...)` | `PathInputs`, `LinkSettings` | `PathPerformance`, `TerminalPerformance`: SINR, MODCOD, margin, capacity, throughput, delay, reason |
| Optical Sharing `pipeline/optical.py` | `share_optical_capacity(schedules, *, performances, scenario, step_count)` | schedules, performances | performances capped per optical link |
| KPI Aggregator `kpi/report.py`, `kpi/usage.py` | `kpi_report(carriers, *, step_s, q, assets, validation)`, `asset_usage(schedules, *, performances, scenario, step_count)` | `CarrierSeries`, `UsageSeries` | `KpiReport`, `list[UsageSeries]` |
| Constraint Validator `validation/validate.py` | `validate_plan(plan, scenario, time_base, *, position_provider)` | study | `ValidationReport {valid, violations, counts}` |
| Pipeline `pipeline/run.py`, `series.py` | `run_simulation(plan, scenario, time_base, *, position_provider)`, `run_series(result)` | study | `SimulationResult` (KPIs, usage), `RunSeries`; raises `PlanRejectedError` |


Plan schema (ADR-E2EPS-021, 022): pydantic models in `src/e2eps/plan/models.py`. A plan holds entries with UTC intervals and terminals with a share and demand. Beams hold one route per terminal, with a single path in signal-flow order (a terminal is in at most one beam per entry, ADR-E2EPS-040), a transmit power per hop and optional interference deltas of the entry's carrier per node, for its rx and tx sides (ADR-E2EPS-028). `schedule_plan` maps entries onto steps as numpy topology arrays for the Evaluator, and `node_power_w` sums the power each node (gateway, satellite, terminal) allocates to carriers per step. Scenario catalogue (ADR-E2EPS-024, 025): pydantic models in `src/e2eps/scenario/models.py` cover nodes with subtypes and RF or optical interfaces, RF carriers, MODCOD tables and fixed impairments per link class. `src/e2eps/scenario/adaptor.py` resolves each hop's link class, technology and interfaces, and gives the per-path regeneration mask, impairment loss, node loss and carrier `LinkSettings`. Position provider (ADR-E2EPS-026): `src/e2eps/position/provider.py` defines the `PositionProvider` interface (node ids and step offsets in, ECEF positions, boresights and a ground mask out) and the in-process `keplerian_provider`; `src/e2eps/position/hops.py` gives per-hop distance, elevation, off-axis angles and line of sight. The pure geometry (WGS-84, circular orbits, dead reckoning, visibility) is in `src/e2eps/geometry/`. Network State Builder (ADR-E2EPS-027): `src/e2eps/link/budget.py` holds the pure RF and optical budget functions; `src/e2eps/network/state.py` sums RF power per transmitting antenna (`rf_power_w`), scales over-budget antennas, and builds `PathInputs` per path (`build_path_inputs`) or per plan entry (`build_entry_inputs`), including the optical capacity cap. Interference (ADR-E2EPS-028): `src/e2eps/interference/delta.py` turns plan deltas into interference power, `I = N (10^(Δ/10) - 1)` per side, and combines it with the computed term per `interference_mode`; plans accept only `delta_only`, the default, and paths without deltas add none (ADR-E2EPS-034); the builder rejects deltas on optical hops. KPI aggregation (ADR-E2EPS-029): `src/e2eps/kpi/stats.py` holds generic masked statistics, `src/e2eps/kpi/service.py` computes the same `ServiceKpis` for a terminal, a carrier or the run from run-length `ServiceGroup` arrays with a scheduled mask, and `src/e2eps/kpi/report.py` builds the pydantic `KpiReport`. Asset utilisation (ADR-E2EPS-030): `src/e2eps/kpi/usage.py` builds per-interface `UsageSeries` of satellites and gateways (RF transmit power, RF bandwidth, and optical throughput per direction and per link), and `src/e2eps/kpi/asset.py` gives mean, peak and p95 use and utilisation and the over-capacity (power-limited) fraction, per interface, per node and per node kind. End-to-end pipeline (ADR-E2EPS-031): `src/e2eps/pipeline/run.py` gives `run_simulation(plan, scenario, time_base, *, position_provider=None, percentiles)`, which validates the plan, schedules it, evaluates every entry, shares each optical link's data rate among the flows routed over it (`src/e2eps/pipeline/optical.py`, ADR-E2EPS-039), assembles run-length `CarrierRun` arrays per carrier (`src/e2eps/pipeline/assembly.py`, unscheduled terminal-steps filled with reason `NOT_SCHEDULED`) and returns a `SimulationResult` with the asset usage and the `KpiReport`; `python -m e2eps run` (`src/e2eps/cli.py`) runs it on JSON files and writes the report. Constraint Validator (ADR-E2EPS-033): `src/e2eps/validation/` gives `validate_plan(plan, scenario, time_base, *, position_provider=None) -> ValidationReport` with tier 0 references and terminal-carrier overlap (`references.py`), tier 1 line of sight, minimum elevation and phased-array scan limit on plan paths (`geometry.py`) and the optical terminal count (`optical.py`), and tier 2 budgets: RF power (`power.py`) and optical link capacity (`optical.py`, ADR-E2EPS-039); `run_simulation` raises `PlanRejectedError` on a tier 0 or 1 violation and keeps the report in `KpiReport.validation`, and `python -m e2eps validate` checks a plan without evaluating it (exit 1 when rejected). This is the demo subset of the target validator: spectrum, capability, EIRP and PFD rules are not implemented. Demo API (ADR-E2EPS-035): `src/e2eps/api/app.py` gives `create_app(*, cors_origins)` with `GET /health` and `POST /validate`, `POST /plan-view` and `POST /run`. They all take `StudyRequest {scenario, plan, time_base}`:
- `/plan-view` returns geodetic node tracks per step (`ecef_to_geodetic`), an orbit ring per satellite (one period, 120 samples, frozen at the epoch GMST) and the scheduled paths of each entry with their hop descriptors: link class, technology, interfaces and spectrum (`src/e2eps/api/plan_view.py`, ADR-E2EPS-037);
- `/run` returns the `KpiReport` and `RunSeries`, the per-step series per carrier, terminal and asset interface (`src/e2eps/pipeline/series.py`);
- a rejected plan answers 422 with its `ValidationReport`, and bodies are strict JSON (NaN and infinities as `null`);
- `POST /assistant` takes `AssistantRequest {message, draft?}` (draft as raw JSON) and returns `AssistantReply {reply, proposal, validation, errors}`; `POST /assistant/stream` sends the same turn as NDJSON (`{"type":"progress","kind":"intent|message|tool|delta","text"}` events, then `{"type":"reply","reply"}` or `{"type":"error","detail"}`); `POST /assistant/reset` answers 204; the non-streamed endpoints answer 503 when the agent is unavailable (ADR-E2EPS-042). `src/e2eps/assistant/` holds the pure prompt and proposal functions (`prompt.py`), study parsing and validation (`study_check.py`, also the agent's `validate_study` tool), the `AssistantAgent` port and `answer` service (`agent.py`), SDK events mapped to progress steps (`progress.py`), the streamed turn (`stream.py`), and the lazy Copilot SDK adapter (`copilot_agent.py`: one persistent session `e2eps-scenario-assistant` in the repository, read-only tools plus `validate_study`).

The full API contract is the generated OpenAPI document in the [Study API ICD](../ICD/e2eps-study-api/README.md) (`make e2eps-openapi`). Cross-system interfaces are defined in [ICD](../ICD/README.md) only.

## 5. Sequence Diagrams

- Implemented: `e2eps_run_implemented` (one run with the real functions and types), `uc_build_study` (assistant and builder), `uc_validate_plan_view`, `uc_run_kpis`; SysML `e2eps-run-activity`.
- Target: `e2eps_run_target` (job, ephemeris cache, conditions and emulation profiles, results publisher), `mode_a_design_validation`, `mode_b_plan_sweep`, `twin_vs_real` (replay an operational plan and calibrate emulators).
- Simulation and emulation split: ADR-E2EPS-007. Step sequence and pipeline phases in Mermaid: [`e2eps-workflows.md`](../../diagrams/e2eps-workflows.md).

## 6. Configuration and Environment

Local only: build, test and lint in Docker Compose (ADR-E2EPS-003); the demo runs as two local processes, uvicorn on port 8000 (`make e2eps-api`) and Vite on port 5180 (`make frontend-dev`). Scenario assistant (ADR-E2EPS-042): `E2EPS_ASSISTANT_MODEL` (default `claude-sonnet-5.5`) and `E2EPS_ASSISTANT_WORKDIR` (default the repository root); the user must be signed in to Copilot.

## 7. Error Handling and Resilience

Implemented: 400 for an invalid study, 422 with the `ValidationReport` for a rejected plan; a terminal outside its path's visibility is unavailable for that step with a reason instead of failing the run. Target: retries of failed step-block jobs by the Orchestrator, partial results marked incomplete in the provenance record (ADR-E2EPS-045). The scenario assistant maps a missing SDK, a missing sign-in and runtime failures to 503 with a readable message, shown as an error turn in the panel (ADR-E2EPS-042).

## 8. Logging, Monitoring, and Alerting

Demo: Python logging and the KPI dashboards tab. Target (ADR-E2EPS-045): OpenTelemetry logs, metrics and traces from every service to a Grafana-style backend; KPI dashboards stay in the workbench.

## 9. Deployment and Infrastructure

- Local: `make e2eps-build`, `make e2eps-run`; diagrams via `make c4-start`.
- One-command local deployment (ADR-E2EPS-048): `scripts/local-deploy.sh` (Linux, also `make local-deploy`) or `scripts\local-deploy.cmd` / `scripts/local-deploy.ps1` (Windows) install `.venv` (Poetry from PATH or bootstrapped into the untracked `.tools/poetry`) and `frontend/node_modules`, then start uvicorn and Vite and stop both on Ctrl+C. Options: install only, skip install, no assistant, smoke test. CI job `local-deploy` smoke-tests both on Ubuntu and Windows.
- Demo, as local processes (ADR-E2EPS-035): `make e2eps-install` (untracked repo-local `.venv`), then `make e2eps-api` (uvicorn on `127.0.0.1:8000`, OpenAPI at `/docs`); `make e2eps-install-assistant` adds the optional Copilot SDK for the scenario assistant (ADR-E2EPS-042); in another terminal, `make frontend-install`, then `make frontend-dev` (Vite on `127.0.0.1:5180`, API URL from `VITE_E2EPS_API_URL`) (ADR-E2EPS-036).
- CI: GitHub Actions (`ci.yml` with the `local-deploy` Ubuntu and Windows smoke test, `docs.yml`). No Kubernetes in the implemented deployment (ADR-E2EPS-003).
- Views: `deployment_local` (implemented: uvicorn API, Vite dev server, Copilot runtime, CI) and `deployment_cloud_target` (vendor-neutral, not implemented: control plane, autoscaled step workers fed by the Redis job queue, optional GPU pool for interference, managed PostgreSQL, TimescaleDB, Redis and Parquet object storage). `deployment_azure_example` maps the same target to Azure (Static Web Apps, Entra ID and API Management, Container Apps with KEDA jobs, PostgreSQL, Blob/ADLS, Managed Redis, Key Vault, Monitor). See ADR-E2EPS-011, 045. Compute and caching: ADR-E2EPS-013.
- Development setup: view `dev_setup_view` (ADR-E2EPS-043).

## 10. Security

Target (ADR-E2EPS-045): OIDC with JWT, roles viewer, engineer and admin, studies owned by teams, a per-team run quota (429), secrets (AI provider credential) in a vault, one assistant session per user and study. Demo: no authentication, local only. The scenario assistant session only has read-only repository tools (`view`, `grep`, `glob`) and `validate_study`; proposals are validated again by the backend and only applied by the user (ADR-E2EPS-042).

## 11. Testing Strategy

- pytest (unit), 80% coverage gate, private functions tested, mypy strict, Ruff (ADR-E2EPS-002).
- Frontend: Vitest with jsdom and Testing Library, ESLint and `tsc`, 80% coverage gate, run with `make frontend-check` (ADR-E2EPS-036).
- Run: `make e2eps-check`; single test: `make e2eps-single-test TEST="tests/test_package.py::test_name"`.

## 12. Dependencies

Python 3.11, numpy 1.26.4, pydantic 2.11.10, fastapi 0.109.2 and uvicorn 0.27.1 (httpx 0.26.0 for tests), pinned in `pyproject.toml`; optional group `assistant` with `github-copilot-sdk` 1.0.35 (ADR-E2EPS-042); frontend on Node 20 with React 19.3, Vite 6.4, TypeScript 5.9 and plotly.js-dist-min 3.7, pinned in `frontend/package-lock.json`; `likec4/likec4:1.61.1` for diagrams.

## 13. Traceability

ADRs: [index](../ADR/README.md). C4: `docs/diagrams/`. SysML: `docs/diagrams/sysml/`. Development setup, AI workflow and prompt log: [`docs/development/`](../../development/README.md) (ADR-E2EPS-046); submission ZIP: `make submission-zip`. ICDs: [register](../ICD/README.md). Challenge: `docs/challenge/`.

## Assumptions and Open Questions for Engineering

Assumptions (to validate):
- A1. The first implementation runs simulation only; emulators are design-only.
- A2. Time-step based simulation; step size configurable per scenario.
- A3. Local single-host deployment (ADR-E2EPS-003).
- A4. Network reconfiguration between plan intervals is seamless and instantaneous: no handover interruption or switching delay is modelled (ADR-E2EPS-015).
- A5. The constellation is stateless between steps; power delivery, thermal and other onboard-state degradation is not modelled and may be added as configuration (ADR-E2EPS-012).
- A6. Carriers and terminals may share a beam and channel through contention; each member of a shared resource has a percentage share in the plan, capped at its demand, with unused share reused by the others (ADR-E2EPS-015, 020). The share is a fraction of the carrier's airtime (time or bandwidth). Each terminal is evaluated on its single plan path, with no backup or failover, and receives its airtime fraction times its own capacity (ADR-E2EPS-023, 040).
- A13. The Results & Metrics Publisher, a local React demo frontend and an AI-assisted Scenario Generator (Copilot adapter only) are in scope for the interview demo (ADR-E2EPS-020). Generated scenario values, including the node path of every carrier, must stay within validated, realistic ranges. The demo frontend visualises the constellation, carriers, paths and endpoints, with a page per carrier and step-by-step time replay.
- A14. User terminals carry one signal at a time; gateways carry many feeder signals coupled through the gateway's power. The power each transmitter allocates to a carrier is given per hop in the plan, and a link shared by several terminals of one carrier is one signal (ADR-E2EPS-022).
- A15. Packet loss is a probability per scenario node, independent between nodes: path loss is `1 - prod(1 - node loss)`. Lost packets still use airtime, so goodput is throughput times `1 - loss` (ADR-E2EPS-024).
- A16. Node subtypes:
  - user terminals: fixed dish, fixed phased array, or maritime mobile;
  - gateways: RF gateway or optical ground station;
  - satellites: transparent or regenerative, with a user phased array, an RF feeder antenna and an optical terminal.

  Each hop's class follows from its node kinds and sets its technology: user and feeder links are RF, while ISLs and optical feeder links are optical. A technology change at a node forces regeneration. An optical hop is up when its power budget meets the receiver sensitivity, and its data rate caps the carrier. Fixed rain and atmospheric losses and a fixed C/I are set per link class (ADR-E2EPS-025).
- A17. Positions use the WGS-84 ellipsoid. Satellites follow unperturbed circular orbits rotated to ECEF with GMST; maritime terminals move along a rhumb line at constant speed and heading. Ground boresight is the geodetic zenith and satellite boresight is nadir. Ground hops need elevation at least 0 for line of sight (minimum elevation applies in the link budget); ISLs must clear the ellipsoid plus a grazing altitude (ADR-E2EPS-026).
- A18. RF budgets use G/T: carrier `C/T` and noise `k * Rs` (symbol rate = bandwidth / (1 + roll-off)), so C/N is Es/N0. Phased arrays have scan loss and a scan limit; dishes track without loss. An RF antenna over its power budget scales all its carriers by budget / total. Optical hops are up or down from their power budget and cap capacity at the data rate. No RF pointing loss or Doppler (ADR-E2EPS-027).
- A19. Plan interference deltas are given per carrier (plan entry), node and side (rx, tx), so they also depend on the incoming link; a link shared by paths of one carrier has one value. Each is the SINR degradation it causes on its own relative to noise, `I = N (10^(Δ/10) - 1)`, and the two sides of a hop add their powers. Optical hops take none. Fixed C/I always applies. Computed co-frequency interference is a future improvement, so plans accept only `delta_only`, the default; a path without deltas adds no plan interference (ADR-E2EPS-028, 034).
- A20. KPIs: throughput counts unserved scheduled steps as 0, while delay, SINR, margin, MODCOD and capacity use served steps only; unscheduled steps are excluded. An outage is a run of scheduled steps with no member served, at step resolution. Carrier utilisation is airtime demand `sum(demand / capacity)` and can exceed 1. Fairness is Jain's index of demand satisfaction (ADR-E2EPS-029).
- A21. Asset utilisation follows the plan's path allocation at every scheduled step; power uses requested power (can exceed 1); bandwidth counts each carrier once per antenna side against the optional `available_bandwidth_hz`; optical use is the carried throughput per link, at both ends, against the link's data rate (ADR-E2EPS-039); statistics cover every run step and pooled levels use the ratio of sums (ADR-E2EPS-030).
- A22. Optical ISLs use the receiving satellite's instantaneous position at the same step as the transmitter: light-time is not applied to the geometry and no point-ahead compensation is needed or modelled. Pointing is ideal apart from the fixed `pointing_loss_db` of each optical terminal (ADR-E2EPS-026, 027).
- A23. A carrier's run-length results cover every terminal of any of its entries; terminal-steps outside its entries are unscheduled, take fixed fill values and reason `NOT_SCHEDULED`, and are excluded from KPIs and reason counts. Positions default to the in-process Keplerian provider (ADR-E2EPS-031).
- A24. The Constraint Validator rejects tier 0 (references, terminal on two carriers at once, no entry in the window) and tier 1 (line of sight, minimum elevation, phased-array scan limit) violations, and only flags tier 2 (budget) violations: RF power over budget and optical links routed above their data rate. Tier 1 also rejects a node linked to more optical peers than its terminal `count` (ADR-E2EPS-039). Tier 1 checks plan paths; optical range and sensitivity are link-budget outcomes. Violations are aggregated per element and rule with the first step, step count and worst value (ADR-E2EPS-033).
- A25. MODCOD selection is ideal adaptive coding and modulation (ACM). The plan sets no MODCOD. At every step, each terminal's path uses the highest MODCOD of its carrier's table whose required SINR is at or below the SINR minus the carrier's implementation loss, and a regenerative path takes its worst segment's MODCOD. Capacity is the symbol rate `bandwidth / (1 + roll-off)` times that MODCOD's net bits per symbol. There is no hysteresis and no target margin, so the MODCOD may change at every step. MODCOD switching time and framing overhead (pilots, headers) are not modelled. There is no constant coding and modulation (CCM) mode, such as a broadcast carrier fixed at its worst terminal's MODCOD (ADR-E2EPS-017, 023).
- A26. Optical hops (ISL and optical feeder links) carry RF carriers as transport and add no noise or interference. Each sits in its own regenerative segment, so it adds no SINR or MODCOD. A hop is up or down from its power budget against the receiver sensitivity and range, and when up it caps each path's capacity at `min(tx, rx) data_rate_bps`. Each optical link (one direction between two nodes) also shares that data rate among all the terminals routed over it: after carrier contention, each flow is cut by the tightest `min(1, capacity / load)` factor over its links, in one pass, without redistribution or queueing; `count` is the number of simultaneous optical peers of a node (ADR-E2EPS-039). User terminals have RF antennas only, so no optical link ends at a terminal (ADR-E2EPS-025, 027, 030).
- A27. A carrier has one centre frequency (`center_frequency_hz`), used on every RF hop of its path (uplink, downlink and feeder). There is no frequency translation at the satellite, so uplink and downlink use the same frequency for path loss and G/T. Supporting a different uplink and downlink frequency per RF hop is a future improvement (see the handoff file).
- A7. A scenario holds several constellation designs and beam layouts; a plan names the design, the beam, the terminal set and the end-to-end node path each carrier uses at each time (ADR-E2EPS-015). The E2EPS does not choose paths.
- A9. Signals couple through the asset's power shared among the signals passing through it, and through interference computed by the Interference Evaluator or given in the plan as a dB delta per step (ADR-E2EPS-016, 017).
- A11. Payload type (transparent or regenerative) is a scenario field per satellite and ISL (ADR-E2EPS-017).
- A12. A carrier has a stable ID and may be assigned to several overlapping beams to protect against outage (ADR-E2EPS-015).
- A10. Doppler, antenna patterns, a MODCOD table and demand per carrier are required scenario inputs provided by Engineering (ADR-E2EPS-016).
- A8. The constraint catalogue (spectrum allocations, payload and terminal limits, regulatory limits) is a scenario input provided by Engineering (ADR-E2EPS-014).

Answered:
- Q10 (decision, ADR-E2EPS-010): calibration uses per-link delay, loss, jitter and throughput/availability by link type and segment, daily aggregation. Exact TM channels remain an Engineering question.
- Q11 (decision): exponentially weighted statistics with a configurable half-life (default 7 days); outliers clipped at the 1st/99th percentile and flagged.
- Q12 (decision): automatic updates create proposed profile versions; Studies use only engineer-approved versions and record the version used.
- The E2EPS consumes per-link impairment profiles, not running emulators (ADR-E2EPS-009).
- Q1 (assumption, to validate with Engineering): constellation defined by scenario parameters (shells, altitude, inclination, satellites per plane, ISL topology, beam layout); start from public filings, replace with official values.
- Q2 (assumption): capacity per beam and per user class; throughput per terminal (P50/P95); availability as % of time per terminal class; latency one-way user to ground with per-hop breakdown; targets from scenario SLAs.
- Q3 (assumption): configurable time step, default 60 s, finer at handover events; first target is one orbital period in minutes on a laptop via vectorised numpy and an ephemeris cache.
- Q4 (assumption, to validate): free-space loss plus ITU-R rain, gas and cloud models with a configurable rain rate; interference computed by the Interference Evaluator (ADR-E2EPS-017).
- Q5 (assumption): population-density grid scaled by terminal class and take rate, from the Demand & Traffic Emulator, overridable in the scenario.
- Q6 (decision): emulation is out of scope for the first implementation; emulator profiles are parameters, so no real-time clock synchronisation is needed now.
- Q7 (decision): deterministic, time-tagged faults in the scenario; stochastic faults with a seed are a later extension.
- Q8 (decision): no authentication in the local first version; add it when hosted.
- Q9 (decision): every result stores scenario, plan, emulator profile and code versions and the random seed; the target run provenance record also holds `schema_version`, ephemeris and weather dataset versions (ADR-E2EPS-045).

Open questions: none outstanding from the first review. The remaining gaps are the clock contract, fault schema and scalability strategy, to be covered by ADRs in the next issue.
