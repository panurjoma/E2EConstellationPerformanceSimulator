# ADR-E2EPS-012: E2EPS Internal Decomposition and Stateless Time-Step Execution

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

The E2EPS is a pure evaluator that measures constellation performance for a scenario and a plan. Static study configuration (frequencies, polarisations, link configuration, SLAs, plan) is known before the run. Time-varying inputs (positions, jitter, loss, attenuation, active faults) change each step. The constellation is assumed stateless between steps.

## Decision

- Decompose the E2EPS into 7 components and 1 internal library (C4 view `e2eps_components`), deliberately consolidated so one worker process image runs the whole pipeline:
  - Run Manager (run lifecycle, static configuration loading, step fan-out).
  - Constraint Validator (hard-constraint checks and violation records, ADR-E2EPS-014).
  - Step Conditions Injector (faults and per-step impairments).
  - Network State Builder (graph and link budgets; memoises reusable stage outputs by input hash, so no separate cache component).
  - Path Binder (binds each carrier's planned path onto the network graph and checks it; does not choose paths, ADR-E2EPS-015).
  - Performance & SLA Evaluator (capacity, throughput, latency, availability and SLA verdict).
  - Results & Metrics Publisher (KPI reduction, per-link and per-area metrics for observability, provenance and publishing).
- Static inputs come from the study configuration. Per-step inputs (positions, impairments, attenuation, faults) are injected at each step. Impairments are sampled with a seed derived from the step index, so runs are reproducible.
- Each time step is independent and can run in parallel. The Step Planner fans out step tasks and the KPI Aggregator reduces the results.
- The Performance Primitives Library (capacity, throughput, queueing delay, availability maths, shared-channel model) lives inside the E2EPS because only the E2EPS uses it. It is a pure-function library behind the Performance & SLA Evaluator. The Path Optimisation Library is not E2EPS-internal: paths are given by the plan, so only the Mission Planner uses it (ADR-E2EPS-015).
- The RF/Link Library stays outside the E2EPS because the Space, Ground and User models also use it. It moves inside only if that stops being true.
- Observability is first-class: the Results & Metrics Publisher emits per-link and per-geographic-cell metrics. A design-only Observability & Dashboards container renders heatmaps and dashboards in the Frontend.

## Assumption

Spacecraft state is not carried between steps. Power delivery degradation, thermal limits and similar onboard state are not modelled. They may be added later as optional configuration, which would break step independence for the affected runs.

## Consequences

- Runs scale horizontally by step and by plan (ADR-E2EPS-011).
- Stage outputs are cacheable by input hash.
- The six components are one deployable (a single worker image, in-process calls). Splitting them later is possible because the boundaries are pure functions over typed inputs.
- Effects that depend on earlier steps (queues, handover hysteresis, onboard state) cannot be modelled without revisiting this ADR.

## Alternatives Not Selected

- Sequential, stateful stepping: simpler for queue and onboard-state effects, but not parallel and not cacheable.
- RF/Link Library inside the E2EPS: rejected because the segment models share it.

## Traceability

ADR-E2EPS-005, 007, 009, 011; C4 `e2eps_components`, `e2eps_run_workflow`; issue #5.
