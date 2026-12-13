# ADR-E2EPS-008: Study Modes and Mission Planner

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

The purpose of the E2EPS is to measure, for a constellation design (link types, terminals, gateways) and a demand, whether the expected SLAs are met. The Digital Twin components around it generate the scenarios and plans to evaluate. Only two E2EPS modules will be implemented; all other components are diagram-only.

## Decision

- The Frontend never calls the E2EPS or the Mission Planner directly. It calls the API Gateway, which calls the Orchestrator. The Orchestrator runs a **Study** (a set of E2EPS runs); the mode is a Study parameter.
- **Mode A, design validation:** one design, demand, SLA targets and a fixed or hand-authored plan from the Scenario & Config Manager. E2EPS outputs KPIs against SLAs (pass/fail, margins, where and when it breaks). Allocation is not in the loop. This is the first-implementation mode.
- **Mode B, plan sweep:** the Mission Planner & Allocation generates candidate plans; E2EPS evaluates each; the plans are ranked against the SLAs. No closed-loop optimisation in the first version.
- SLA targets (per terminal class: availability, throughput, latency) are part of the scenario.
- The Constellation Scheduler and the Network Control & Resource Manager are merged into one design-only component, **Mission Planner & Allocation**. It plans only; it does not measure.
- The mission plan is a versioned, time-tagged configuration timeline (beam, frequency, power, gateway assignment) in the scenario schema.
- Emulators are design-only input feeds, see ADR-E2EPS-009 (this replaces the earlier confirmation-step idea).
- E2EPS stays a pure evaluator and never decides allocations.

## Consequences

Both modes share the E2EPS and the scenario schema; only the plan source differs. A single UI contract serves both modes. Closed-loop optimisation and reactive control are deferred extensions.

## Alternatives Not Selected

- Frontend directly to E2EPS: couples the UI to the evaluator and hides Study and plan management.
- Separate Scheduler and Network Control components: same idea at this level, more boxes.
- Closed-loop planner in the first version: more scope than the challenge needs.

## Traceability

ADR-E2EPS-005, 007; TDD 2.3; C4 `solution_architecture`, `mode_a_design_validation`, `mode_b_plan_sweep`; issue #3.
