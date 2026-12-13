# E2EPS Workflow Diagrams

Companion to the C4 views `e2eps_components` (software architecture) and `e2eps_run_workflow` (dynamic run view). See ADR-E2EPS-012. Mermaid is used so the diagrams can be zoomed on GitHub.

## 1. One time step (sequence)

Steps are independent and stateless, so many of these run in parallel.

```mermaid
sequenceDiagram
    autonumber
    participant RM as Run Manager
    participant CI as Step Conditions Injector
    participant NS as Network State Builder
    participant OM as Orbit Model
    participant LL as RF/Link Library
    participant PR as Path Resolver
    participant PL as Path Optimisation Library
    participant PE as Performance & SLA Evaluator
    participant PF as Performance Primitives Library
    participant RP as Results & Metrics Publisher

    RM->>CI: step task (t, static config ref)
    CI->>NS: active faults + sampled delay, loss, jitter, attenuation per link
    NS->>OM: positions and visibility at t
    OM-->>NS: ephemeris, visibility
    NS->>LL: geometry + link parameters per link
    LL-->>NS: link budget (SINR, throughput) per link
    NS->>PR: graph + link state
    PR->>PL: topology, demand, link state
    PL-->>PR: primary and alternative paths
    PR->>PE: paths with link state
    PE->>PF: capacity, throughput, delay, availability formulas
    PF-->>PE: per-path and per-link performance
    PE->>RP: step result + SLA verdict
    RP-->>RM: step done
```

Main data exchanged:

| Hop | Data |
|---|---|
| Run Manager to Injector | Step index, time, reference to the immutable run input |
| Injector to Network State Builder | Active faults, per-link delay, loss, jitter and attenuation samples (seeded by step index) |
| Network State Builder to Orbit Model | Time, constellation and terminal/gateway positions |
| Network State Builder to RF/Link Library | Geometry, frequency, polarisation, link type, impairments |
| Path Resolver to Path Library | Graph, demand, link state |
| Evaluator to Primitives Library | Paths, link capacities, demand, delays |
| Publisher output | Step result, SLA verdict, per-link and per-geographic-cell metrics |

## 2. One run (mode A vs mode B)

The Orchestrator starts one run in mode A and one run per candidate plan in mode B. The E2EPS itself is identical in both modes.

```mermaid
flowchart TD
    O[Orchestrator] -->|run job: scenario snapshot, plan, impairment profiles, window, step| RM[Run Manager]
    RM -->|static configuration: frequencies, polarisations, links, SLAs| STEPS
    subgraph STEPS[Independent time steps, in parallel]
        direction LR
        S1[Step 1] ~~~ S2[Step 2] ~~~ SN[Step N]
    end
    STEPS -->|step results| RP[Results & Metrics Publisher]
    RP -->|KPIs, per-link and per-area metrics, provenance| DS[(Data Store)]
    RP -->|time-step state| EB[[Event Bus]]
    DS --> DASH[Observability & Dashboards]
    DS -->|mode A: pass or fail, margins| FE[Frontend]
    DS -->|mode B: KPIs per plan| MP[Mission Planner: rank plans]
    MP --> FE
```

| | Mode A (design validation) | Mode B (plan sweep) |
|---|---|---|
| Plan | Fixed or hand-authored | One candidate plan per run |
| Runs | One | N, in parallel |
| Result use | SLA pass or fail, margins, where and when it breaks | KPIs per plan, ranked by the Mission Planner |
| E2EPS behaviour | Same pipeline | Same pipeline |
