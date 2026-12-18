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

Status (ADR-E2EPS-043): **bold** = implemented or partial, plain = target.

```mermaid
flowchart LR
    users["Engineers"]
    ext["Externals: Flight Dynamics, Weather,<br/>Spectrum DB, Network Management,<br/>Production Telemetry, Identity, AI provider"]

    subgraph dt["Digital Twin"]
        SC["**Study Contract**<br/>scenario, plan, time base"]
        WB["**Workbench & Platform**<br/>frontend, API, scenario assistant,<br/>scenario manager, orchestrator"]
        PM["**Physical Models**<br/>orbit, RF/link, propagation, interference"]
        E2["**E2EPS**<br/>validate, evaluate, KPIs"]
        PLN["Planning<br/>mission planner, constraint rules"]
        EMU["Emulation<br/>gateway, terminal, spacecraft, demand"]
        DP["**Data Platform**<br/>repository, catalogue, results,<br/>ephemeris, profiles, telemetry, bus"]
    end

    users -->|REST, NDJSON| WB
    WB -->|study| E2
    WB -->|mode B| PLN
    PLN -->|candidate plans| E2
    E2 -->|in-process| PM
    E2 -.->|Parquet profiles| EMU
    E2 -->|results| DP
    WB --> DP
    SC -.- WB
    SC -.- E2
    ext -.->|feeds, OIDC, assistant| dt
```

The diagram summarises the C4 view `dt_subsystems`; target interfaces and external formats are in the [ICD register](docs/architecture/ICD/README.md) (ADR-E2EPS-045); explore the interactive C4 version with `make c4-start`. Deployment views (local and cloud target) are in the same C4 model. Details: [TDD](docs/architecture/TDD/e2eps-tdd.md), [ADR index](docs/architecture/ADR/README.md).

## E2EPS internals

The E2EPS runs in two phases: **validate the plan** (reject it with reasons if a hard constraint fails), then evaluate **independent, stateless time steps in parallel**. Hard constraints (frequencies, power, line of sight, elevation, payload limits) make a plan valid or not; soft metrics (delay, throughput, availability, capacity) are KPIs and never invalidate a plan. Signals couple only through the power shared at an asset and through interference. Reconfiguration between plan intervals is seamless and instantaneous. A carrier has an ID and may be served by several overlapping beams for outage protection.

As implemented (ADR-E2EPS-043); the target adds the Run Manager with step blocks, the Conditions Injector and the Results Publisher:

```mermaid
flowchart LR
    API["API / CLI"] --> CV["Constraint Validator<br/>references, geometry, power"]
    CV -->|valid| PS["Plan Scheduler<br/>entries to steps"]
    PS --> NS["Network State Builder<br/>C, N, I per hop"]
    PP["Position Adapter<br/>Keplerian circular orbits"] --> NS
    IE["Interference Evaluator<br/>plan dB deltas"] --> NS
    NS --> PE["Performance Evaluator<br/>SINR, MODCOD, throughput, delay"]
    PE --> PL[("e2eps-perf library")]
    PE --> OS["Optical Sharing"]
    OS --> KA["KPI Aggregator<br/>percentiles, asset usage"]
    KA --> FE["Frontend: plan view, KPI dashboards"]
```

Where to look:

| Topic | Location |
|---|---|
| C4 views (`index`, `dt_context`, `dt_subsystems`, `dt_containers`, `dt_containers_implemented`, `e2eps_components`, `e2eps_components_implemented`) | `docs/diagrams/`, serve with `make c4-start` |
| Dynamic views (`e2eps_run_implemented`, `e2eps_run_target`, `uc_build_study`, `uc_validate_plan_view`, `uc_run_kpis`, `mode_a_design_validation`, `mode_b_plan_sweep`, `twin_vs_real`) | same C4 model |
| Deployment and dev setup views (`deployment_local`, `deployment_cloud_target`, `deployment_azure_example`, `dev_setup_view`) | same C4 model |
| SysML BDD, IBD, run activity, requirements | `docs/diagrams/sysml/`, render with `make sysml-build` |
| Simplified talk views (`dev_setup`, `dt_context`, `e2eps_modules`, `workflow_simplified`, `workflow_production`, `cloud_scaling`, `cloud_providers`) | [`docs/delivery/`](docs/delivery/README.md), serve with `make delivery-c4-preview` |
| Interfaces (Study API OpenAPI, target interface register) | [`docs/architecture/ICD/`](docs/architecture/ICD/README.md) |
| Step sequence, run flow, pipeline phases | [`docs/diagrams/e2eps-workflows.md`](docs/diagrams/e2eps-workflows.md) |
| Decisions | [ADR index](docs/architecture/ADR/README.md): ADR-E2EPS-001 to 052 (012 to 020 the E2EPS design, 031 to 042 the implementation and demo, 043 to 052 the architecture refresh and deliverables) |
| Implementation status and handoff | [`docs/architecture/TDD/e2eps-implementation-status.md`](docs/architecture/TDD/e2eps-implementation-status.md) |
| Performance library implementation plan | [`docs/architecture/TDD/e2eps-perf-library-implementation-plan.md`](docs/architecture/TDD/e2eps-perf-library-implementation-plan.md) |

## Demo scope

The demo (#18, #25) runs as two local processes: the FastAPI study API (validate, plan view, run, scenario assistant) and a React frontend with three tabs:
- **Study builder**, with the Copilot scenario assistant;
- **Scenario and plan**, with validation and the 3D or flat plan view;
- **KPI dashboards**.

The Results & Metrics Publisher (#8), the AI-assisted Scenario Generator (#9) and the rest of the planned frontend (#10, ADR-E2EPS-020) were closed without implementation; the scenario assistant (ADR-E2EPS-042) covers part of the generator interactively.

## Scope: three segments

```mermaid
flowchart LR
    U[User Segment<br/>user terminals] <--> S[Space Segment<br/>satellites and payload] <--> G[Ground Segment<br/>gateways, network stations, cloud]
```

All three segments are modelled. User terminals can be fixed or moving, for example the Caribbean cruise ship. Satellites have RF beams, optical ISLs and payload power limits. Gateways connect to the ground network.

## Repository map

| Path | Content |
|---|---|
| `docs/challenge/` | Original technical challenge (requirements) |
| `docs/diagrams/` | C4 (LikeC4) model and PNG exports, `sysml/` (PlantUML SysML views), sequence and dynamic-flow diagrams |
| `docs/architecture/` | [Guidelines](docs/architecture/README.md), ADRs, arc42, TDD (updated with every decision), ICDs, [implementation status](docs/architecture/TDD/e2eps-implementation-status.md) |
| `docs/development/` | [Development setup and AI workflow](docs/development/README.md) the curated [prompt log](docs/development/prompt-log.md) and the [session report](docs/development/session-report.md) (ADR-E2EPS-046, 052) |
| `docs/presentation/` | [Challenge presentation](docs/presentation/README.md): one self-contained HTML file (ADR-E2EPS-047) |
| `docs/delivery/` | [Delivery package](docs/delivery/README.md) for the 30-minute talk: seven simple diagrams, a short unbranded deck and a run sheet (ADR-E2EPS-049) |
| `src/e2eps/`, `tests/` | Python package (pipeline, validator, CLI, API, scenario assistant) and tests |
| `libs/e2eps-perf/` | Performance library (SINR, MODCOD, throughput, delay, availability, contention), a separate Poetry package (ADR-E2EPS-019) |
| `frontend/` | React, Vite and TypeScript demo frontend, with the bundled example studies in `public/examples/` (ADR-E2EPS-036) |
| `scripts/` | [Local deployment](#local-deployment) for Linux and Windows (ADR-E2EPS-048) and the frontend debug helper |
| `docker/`, `Makefile` | Docker Compose build, test and diagram targets; `make help` lists them |
| `.github/` | Copilot instructions, [agents](.github/agents/WORKFLOW.md), GitHub Actions CI |

## Status

- **Design:** done.
  - C4 model with implemented and target status, and SysML views.
  - ADR-E2EPS-001 to 052, TDD, arc42 and ICDs.
- **Implemented:**
  - the `e2eps-perf` library (#7) and the Evaluator core (#12);
  - the core pipeline from plan to KPIs (#14), with the `python -m e2eps run` CLI;
  - the simple Constraint Validator (#16);
  - the demo: API, Study builder, plan view and KPI dashboards (#18), and the Copilot scenario assistant (#25);
  - the architecture refresh, development record and challenge presentation (#24);
  - the local deployment scripts (ADR-E2EPS-048);
  - the simplified delivery package for the talk (ADR-E2EPS-049).
- **Not implemented:** see [Future improvements](#future-improvements).

The handoff file for new sessions is [e2eps-implementation-status.md](docs/architecture/TDD/e2eps-implementation-status.md).

## Local deployment

One command installs everything inside the repository and starts the demo. It needs **Python 3.11** and **Node 20 or later**. Poetry is optional: when it is not on PATH, the script installs it into the untracked `.tools/poetry`. Nothing is installed outside the repository. The Python environment goes to `.venv` and the npm packages to `frontend/node_modules`, both untracked. Then the API starts on http://127.0.0.1:8000 (`/docs` for OpenAPI) and the frontend on http://127.0.0.1:5180. Ctrl+C stops both.

| Linux | Windows |
|---|---|
| `./scripts/local-deploy.sh` (or `make local-deploy`) | `scripts\local-deploy.cmd` (cmd or Explorer) or `.\scripts\local-deploy.ps1` (PowerShell) |
| `--install-only`, `--skip-install`, `--no-assistant`, `--smoke-test` | `-InstallOnly`, `-SkipInstall`, `-NoAssistant`, `-SmokeTest`, `-ApiPort 8010`, `-Python <path>` |
| `PYTHON=/path/python3.11`, `E2EPS_API_PORT=8010` | `$env:PYTHON`, `$env:E2EPS_API_PORT` |

A second run only checks the environments, and `--skip-install` starts right away. The frontend port is fixed at 5180, because the API allows only that origin. The scenario assistant also needs a Copilot sign-in; without one, it replies with the reason and the rest of the demo works. The CI job `local-deploy` runs the smoke test on Ubuntu and Windows.

## Getting started (development)

The checks run in Docker. Run `make help` to list all targets.

```bash
make e2eps-check     # ruff, mypy, unit tests with coverage (same as CI)
make frontend-check  # frontend lint, type check, tests with coverage and build
make e2eps-run       # run the production image
make c4-start        # serve the C4 diagrams at http://localhost:5173
make c4-validate     # validate the C4 model
make delivery-c4-preview  # serve the simplified talk diagrams at http://localhost:5174
make sysml-build     # render the SysML views to docs/diagrams/sysml
make submission-zip  # ZIP in dist/submission: SUBMISSION.md, delivery/, session/ and a clean clone with git history (needs a clean tree)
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

For development, run the local API for the demo frontend (ADR-E2EPS-035) as its own process with auto-reload, at http://127.0.0.1:8000 (OpenAPI docs at `/docs`). Each endpoint takes the scenario, plan and time base as one JSON body:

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

## Future improvements

These are recorded in the [handoff file](docs/architecture/TDD/e2eps-implementation-status.md#future-improvements) and the target C4 views.

- **Run Manager:** step blocks, the step cache and parallel steps; then the **Conditions Injector** (weather, outages) and the **Results Publisher**.
- **Computed co-frequency interference:** co-frequency carriers at the same receiver add to I, with antenna discrimination (ADR-E2EPS-028). Today only the plan's dB deltas are accepted (`delta_only`, ADR-E2EPS-034).
- **Frequency switch on RF hops:** a different uplink and downlink frequency per hop (for example Ka 30 GHz up, 20 GHz down), used by the link budget, the spectrum checks and the interference.
- **Full Constraint Validator:** spectrum, capability, EIRP and PFD rules (ADR-E2EPS-014).
- **Propagation:** ITU-R rain, gas, cloud and scintillation models fed by weather data.
- **Data Platform:** a results store and catalogue (PostgreSQL), time series (TimescaleDB), Parquet profiles and historical telemetry. These would enable twin-versus-real comparison.
- **Planning and emulation:** the mission planner for mode B plan sweeps, and the gateway, terminal, spacecraft and demand emulators.
- **Scenario assistant:** JSON patch proposals instead of the whole study, and a stop button.
- **Deployment:** containers for the API and frontend, then the cloud target (`deployment_cloud_target`, `deployment_azure_example`) with autoscaled step workers for large studies; Orbit Model as a gRPC service (ADR-E2EPS-032).

## License

See [LICENSE](LICENSE).
