# E2EConstellationPerformanceSimulator
The **E2EPS** (End-to-End Performance Simulator) assesses how well a satellite constellation performs, before and while it is built. It is part of the wider **Digital Twin** tool suite for the Rivada 600 constellation.

## What it answers

| Question | Metric |
|---|---|
| How much traffic can the constellation carry? | **Capacity** |
| What data rate does a user actually get? | **User throughput** |
| How often is service available to the user? | **Availability** |
| How long does data take from user to ground? | **Latency** |

## How it works

The E2EPS models the **physics** of the constellation, not packet-by-packet network behaviour: orbits, radio link budgets, line of sight and coverage geometry.

```mermaid
flowchart LR
    A[Orbital dynamics<br/>where are the satellites?] --> B[Line of sight and coverage<br/>who sees whom?]
    B --> C[Dynamic RF link budget<br/>how good is each link?]
    C --> D[Performance KPIs<br/>capacity, throughput,<br/>availability, latency]
```

## Solution architecture

The E2EPS evaluates a constellation design, link types, terminals and gateways against the expected demand and SLAs. The wider Digital Twin generates the scenarios and plans it evaluates. The frontend always goes through the API Gateway and the Orchestrator, which runs a *Study* in one of two modes:

- **Mode A, design validation:** does the design meet the SLAs for the demand?
- **Mode B, plan sweep:** generate candidate mission plans, evaluate each, rank them.

```mermaid
flowchart LR
    users["Systems / RF / Network<br/>Engineers"]
    ptm["Production Telemetry<br/>(external, historical TM)"]
    ai["AI Provider<br/>(external, Copilot first)"]

    subgraph platform["Digital Twin: platform"]
        FE["Frontend (React demo)<br/>scenario, demand, SLAs, faults,<br/>emulator config tab,<br/>study mode, observability"]
        GW["API Gateway"]
        ORC["Orchestrator<br/>runs Studies, supplies the time base"]
        SGEN["Scenario Generator<br/>(AI assisted, demo)"]
        SCN["Scenario & Config Manager<br/>design, demand, SLAs, plans"]
        MP["Mission Planner & Allocation<br/>(design-only)"]
        CAL["Emulator Calibration<br/>(design-only, future)"]
        DS[("Data & Results Store")]
    end

    subgraph eval["Evaluation"]
        E2["E2EPS<br/>capacity, throughput,<br/>latency, availability"]
    end

    subgraph emu["Emulation (design-only, per link, link type from scenario)"]
        DE["Demand & Traffic<br/>Emulator"]
        GE["Gateway / Network<br/>Emulator"]
        TE["Terminal Emulator"]
        SE["Spacecraft Segment<br/>Emulator (mode B)"]
    end

    users --> FE
    FE -->|REST| GW
    GW -.->|WebSocket telemetry| FE
    GW -->|REST| SCN
    GW -->|REST| ORC
    GW -->|"scenario design chat"| SGEN
    SGEN -->|"validated scenario"| SCN
    SGEN -.->|"assistant session"| ai
    GW -->|query KPIs| DS
    SCN --> DS
    ORC -->|load scenario| SCN
    ORC -->|"mode B: request plans"| MP
    MP -->|read design, demand, SLAs| SCN
    MP -->|store plans, rank KPIs| DS
    ORC -->|"job queue: one run per plan"| E2
    E2 -->|KPIs, Parquet| DS
    ptm -.->|historical TM, future| CAL
    CAL -.->|recency-weighted emulator profiles| SCN
    DE -->|demand profiles| SCN
    ORC -->|"Redis Streams: start per link + profile"| GE
    ORC -->|"Redis Streams: start per link + profile"| TE
    ORC -->|"Redis Streams: start per link + profile"| SE
    GE -->|impairment profile per link| E2
    TE -->|impairment profile per link| E2
    SE -->|impairment profile per link| E2
```

The diagram is derived from the C4 view `solution_architecture`; explore the interactive C4 version with `make c4-start`. Deployment views (local and cloud target) are in the same C4 model. Details: [TDD](docs/architecture/TDD/e2eps-tdd.md), [ADR index](docs/architecture/ADR/README.md).

## E2EPS internals

The E2EPS runs in two phases: **validate the plan** (reject it with reasons if a hard constraint fails), then evaluate **independent, stateless time steps in parallel**. Hard constraints (frequencies, power, line of sight, elevation, payload limits) make a plan valid or not; soft metrics (delay, throughput, availability, capacity) are KPIs and never invalidate a plan. Signals couple only through the power shared at an asset and through interference. Reconfiguration between plan intervals is seamless and instantaneous. A carrier has an ID and may be served by several overlapping beams for outage protection.

```mermaid
flowchart LR
    RM["Run Manager<br/>partitions steps, clock contract"] --> CV["Constraint Validator<br/>tiers 0 and 1, reject with reasons"]
    CV --> CI["Conditions Injector<br/>positions, jitter, attenuation, faults"]
    CI --> NS["Network State Builder<br/>C and N per carrier hop (memoised)"]
    NS --> IE["Interference Evaluator<br/>I per hop or plan dB delta"]
    NS --> PB["Path Binder<br/>plan paths onto the network graph"]
    IE --> PE
    PB --> PE["Performance & SLA Evaluator<br/>C/(N+I), MODCOD, KPIs"]
    PE --> PL[("e2eps-perf library<br/>SINR, MODCOD, throughput,<br/>delay, availability, contention")]
    PE --> RP["Results & Metrics Publisher<br/>KPIs, heatmaps, dashboards"]
    RP --> FE["Demo frontend (React)"]
```

Where to look:

| Topic | Location |
|---|---|
| C4 views (`e2eps_context`, `digital_twin_containers`, `platform_flow`, `model_flow`, `solution_architecture`, `e2eps_components`) | `docs/diagrams/`, serve with `make c4-start` |
| Dynamic views (`e2eps_run_workflow`, `mode_a_design_validation`, `mode_b_plan_sweep`, `emulator_calibration`) | same C4 model |
| Deployment views (`deployment_local`, `deployment_cloud_target`, `deployment_azure_example`) | same C4 model |
| Step sequence, run flow, pipeline phases | [`docs/diagrams/e2eps-workflows.md`](docs/diagrams/e2eps-workflows.md) |
| Decisions | [ADR index](docs/architecture/ADR/README.md) (ADR-E2EPS-012 to 020 cover the E2EPS) |
| Performance library implementation plan | [`docs/architecture/TDD/e2eps-perf-library-implementation-plan.md`](docs/architecture/TDD/e2eps-perf-library-implementation-plan.md) |

## Demo scope

For the interview demo the project also includes the Results & Metrics Publisher, a local React frontend, and an AI-assisted Scenario Generator (Copilot adapter first) that asks only the significant design questions, generates the node path of each carrier and keeps generated values within realistic ranges. The frontend shows the constellation, carriers with their paths and the endpoints, has a page per carrier with its basic configuration, and replays the scenario step by step in time (ADR-E2EPS-020).

## Scope: three segments

```mermaid
flowchart LR
    U[User Segment<br/>user terminals] <--> S[Space Segment<br/>satellites and payload] <--> G[Ground Segment<br/>gateways, network stations, cloud]
```

> First version: a high-level overview. Each part of the constellation will be added as the design progresses.

## Repository map

| Path | Content |
|---|---|
| `docs/challenge/` | Original technical challenge (requirements) |
| `docs/diagrams/` | C4 (LikeC4), sequence and dynamic-flow diagrams |
| `docs/architecture/` | [Guidelines](docs/architecture/README.md), ADRs, arc42, TDD (updated with every decision), ICDs |
| `src/e2eps/`, `tests/` | Python package and tests |
| `libs/e2eps-perf/` | Performance library (SINR, MODCOD, throughput, delay, availability, contention), a separate Poetry package (ADR-E2EPS-019) |
| `docker/`, `Makefile` | Local Docker Compose build, test and diagram targets |
| `.github/` | Copilot instructions, [agents](.github/agents/WORKFLOW.md), GitHub Actions CI |

## Status

Design is documented (C4 model, ADR-E2EPS-001 to 042, TDD, arc42). Implemented so far: the `e2eps-perf` library (issue #7), the Evaluator core (#12), the core pipeline from plan to KPIs (#14) (scenario catalogue, position provider, link budget, plan interference deltas, service and asset KPIs, and the `python -m e2eps run` CLI), and the simple Constraint Validator (#16): references, primary-path geometry and power budgets, with `python -m e2eps validate`. The current state and next steps are in [e2eps-implementation-status.md](docs/architecture/TDD/e2eps-implementation-status.md), the handoff file for new sessions. The frontend–backend demo (#18) has a FastAPI validate and run API, a Study builder, a plan view and KPI dashboards; the Study builder also has a Copilot scenario assistant (#25). The Results & Metrics Publisher (#8), Scenario Generator (#9) and the rest of the demo frontend (#10) were closed without implementation. Next: the architecture refresh, development setup and challenge presentation (#24). The Run Manager and computed co-frequency interference are future improvements.

## Getting started

Requires Docker. Run `make help` to list all targets.

```bash
make e2eps-check     # ruff, mypy, unit tests with coverage (same as CI)
make e2eps-run       # run the production image
make c4-start        # serve the C4 diagrams at http://localhost:5173
make c4-validate     # validate the C4 model
```

Run a plan end to end and write the KPI report (ADR-E2EPS-031), here on the golden test scenario:

```bash
PYTHONPATH=src:libs/e2eps-perf/src python -m e2eps run \
  --plan tests/pipeline/golden/plan.json \
  --scenario tests/pipeline/golden/scenario.json \
  --time-base tests/pipeline/golden/time_base.json \
  --out report.json
```

Check a plan against the scenario constraints without evaluating it (ADR-E2EPS-033). It prints one line per violation (`reject` for tiers 0 and 1, `flag` for tier 2) and exits 1 when the plan is rejected. `run` validates first as well:

```bash
PYTHONPATH=src:libs/e2eps-perf/src python -m e2eps validate \
  --plan tests/pipeline/golden/plan.json \
  --scenario tests/pipeline/golden/scenario.json \
  --time-base tests/pipeline/golden/time_base.json
```

Run the local API for the demo frontend (ADR-E2EPS-035) as its own process, at http://127.0.0.1:8000 (OpenAPI docs at `/docs`). Each endpoint takes the scenario, plan and time base as one JSON body:

- `POST /validate` returns the validation report;
- `POST /plan-view` returns node tracks and scheduled paths per step;
- `POST /run` returns the KPI report and per-step series;
- `GET /health` reports the status.

```bash
make e2eps-install   # locked dependencies in the untracked repo-local .venv
make e2eps-api       # uvicorn with auto-reload on port 8000
```

Run the demo frontend (ADR-E2EPS-036) in a second terminal. It needs Node 20 and opens at http://127.0.0.1:5180. Its **Scenario and plan** tab loads the three JSON files or a bundled example (a 24-satellite constellation, a Caribbean cruise study with a moving ship served from Miami, or the basic golden study). You can then validate the plan and replay it on a 3D globe or a flat map: satellites with their orbits, RF beams spread to a footprint and optical lasers (ISLs included) as single lines, carrier by carrier. Side tabs list the links per hop and the constellation by orbital plane. The **KPI dashboards** tab runs the same study through `/run`. It shows KPI cards, time series, the MODCOD distribution and asset utilisation (bars and a heatmap) for the whole run, a carrier or a terminal, with a marker that follows the shared step. The leftmost **Study builder** tab edits a copy of a reference study: carriers, plan entries and routes, assets and the constellation (with a Walker generator), plus raw JSON. Every edit is validated live, and **Apply** sends the result to the other tabs, while **Download** saves the JSON files. All tabs keep their state when you switch between them.

The Study builder also has a **Scenario assistant** (ADR-E2EPS-042). It sends your request and the current draft to a GitHub Copilot agent through the API. The agent can read the repository and validate studies, and its proposal can be loaded into the builder after the backend checks it. The agent uses a single persistent session (`e2eps-scenario-assistant`) opened in this repository, with `claude-sonnet-5.5` by default (`E2EPS_ASSISTANT_MODEL` overrides it). It needs the optional SDK and a Copilot sign-in:

```sh
make e2eps-install-assistant   # adds github-copilot-sdk (optional Poetry group "assistant")
```

Without them, the assistant replies with an error that gives the reason, and the rest of the demo works as usual. While the agent works, the panel shows its steps live: files read, searches, validation runs and messages, plus the text it is writing. A large study can take a couple of minutes, because the agent writes the whole study.

```bash
make frontend-install   # npm ci into the untracked frontend/node_modules
make frontend-dev       # Vite dev server on port 5180
make frontend-check     # lint, type check, tests with coverage and build
```

When port 8000 is taken, run the API elsewhere and point the frontend at it: `make e2eps-api API_PORT=8010` and `VITE_E2EPS_API_URL=http://127.0.0.1:8010 make frontend-dev`. The 3D globe texture is bundled; the flat map coastlines load from the Plotly CDN, so they need internet access.

To debug the backend, start the VS Code launch config **Debug: E2EPS API (FastAPI, port 8020)**. It runs uvicorn under debugpy with the repo-local `.venv`. Then run `./scripts/frontend-dev.sh`: it serves the frontend on port 5180 against the API on port 8020, and `E2EPS_API_PORT` overrides that port.

## License

See [LICENSE](LICENSE).
