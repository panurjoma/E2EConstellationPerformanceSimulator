# E2EPS Workflow Diagrams

Companion to the C4 views `e2eps_components_implemented` and `e2eps_run_implemented` (as implemented) and `e2eps_components` and `e2eps_run_target` (target), see ADR-E2EPS-012 and 043. Mermaid is used so the diagrams can be zoomed on GitHub. Section 0 is the implemented run; sections 1 to 3 are the target design. The Path Binder was dropped: plans carry one explicit path per terminal (ADR-E2EPS-040).

## 0. One run as implemented (sequence)

Synchronous and in-process: `POST /run` or `python -m e2eps run`. Every function works on numpy arrays over the steps of an entry.

```mermaid
sequenceDiagram
    autonumber
    participant API as API / CLI
    participant PL as run_simulation
    participant CV as validate_plan
    participant PS as schedule_plan
    participant PP as keplerian_provider
    participant NS as build_entry_inputs
    participant EV as evaluate_path
    participant OS as share_optical_capacity
    participant KP as kpi_report, asset_usage

    API->>PL: Plan, Scenario, TimeBase
    PL->>CV: plan, scenario, time base, positions
    CV-->>PL: ValidationReport (rejected: PlanRejectedError, 422)
    PL->>PS: plan, time base
    PS-->>PL: EntrySchedule per entry (steps, terminals, paths, hop power)
    loop every entry
        PL->>NS: EntrySchedule, scenario, PositionProvider, RF power per antenna
        NS->>PP: node ids, step offsets
        PP-->>NS: NodeStates (ECEF, boresight, ground mask)
        NS-->>PL: PathInputs per terminal (C, N, I per hop, distances)
        PL->>EV: PathInputs, LinkSettings
        EV-->>PL: PathPerformance (SINR, MODCOD, capacity, delay, reason)
    end
    PL->>OS: schedules, TerminalPerformance
    OS-->>PL: performances capped per optical link
    PL->>KP: CarrierSeries, UsageSeries, step_s, ValidationReport
    KP-->>API: KpiReport (percentiles, carriers, terminals, assets), RunSeries
```


## 1. One time step (sequence)

Steps are independent and stateless, so many of these run in parallel.

```mermaid
sequenceDiagram
    autonumber
    participant RM as Run Manager
    participant CV as Constraint Validator
    participant CI as Step Conditions Injector
    participant NS as Network State Builder
    participant OM as Orbit Model
    participant LL as RF/Link Library
    participant IE as Interference Evaluator
    participant PE as Performance & SLA Evaluator
    participant PF as Performance Primitives Library
    participant RP as Results & Metrics Publisher

    RM->>CV: pre-run: plan, catalogue, geometry over the window
    CV-->>RM: valid, or rejected with reasons (returned to the Frontend)
    RM->>CI: step task (t, static config ref)
    CI->>NS: active faults + sampled delay, loss, jitter, attenuation per link
    NS->>OM: positions and visibility at t
    OM-->>NS: ephemeris, visibility
    NS->>LL: geometry + link parameters per link
    LL-->>NS: link budget (SINR, throughput) per link
    NS->>CV: per step: shared power, EIRP, PFD
    CV->>RP: violations at t (element, constraint, value, limit)
    NS->>IE: geometry, power, gains per carrier hop
    IE-->>NS: aggregate interference per hop (computed or plan dB delta)
    NS->>PE: each terminal's plan path with link state
    PE->>PF: C/(N+I), transparent or regenerative combination, MODCOD, capacity, delay, availability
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
| Network State Builder to Evaluator | Per-hop link state along each terminal's plan path |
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

## 3. Pipeline phases and validation tiers

```mermaid
flowchart TD
    P[Plan + constraint catalogue + demand + scenario] --> T0{Tier 0: static checks<br/>frequency, power, polarisation, capability, structure}
    T0 -->|fail| REJ[Reject, reasons back to the Frontend; mode B skips the candidate]
    T0 -->|pass| T1{Tier 1: geometry over the window<br/>line of sight, elevation, hop visibility}
    T1 -->|fail| REJ
    T1 -->|pass| STEP[Parallel time steps: per carrier hop<br/>geometry, antenna gain, impairments, Doppler, link budget, MODCOD, delay, shared power]
    STEP -->|hop result already computed| CACHE[(Reuse cached hop result)]
    STEP --> T2[Tier 2 per step: shared power, EIRP, PFD, payload limits]
    T2 --> V[Violations recorded per step, link and area]
    STEP --> K[KPIs: capacity, throughput, delay, availability + SLA verdict]
    V --> OBS[Dashboards and Frontend]
    K --> OBS
    K --> RANK[Mode B ranking excludes non-compliant plans by default]
```

Hard constraints decide validity. Delay, throughput, availability and capacity are KPIs against the SLA targets and never invalidate a plan. See ADR-E2EPS-014 and ADR-E2EPS-016.
