# ADR-E2EPS-018: Clock Contract and Fault Schema

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

Steps are independent and stateless (ADR-E2EPS-012). The time base and the fault events must be defined so that every step is reproducible and a fault can be evaluated from the step time alone.

## Decision

**Clock contract**
- The run job carries the time base: `epoch_utc` (start), `window` (duration), `step_s` (step size, configurable per scenario) and `time_scale = UTC`. Conversions to other scales (for example UT1 or TT for orbit propagation) happen inside the Orbit Model.
- Step `k` has time `epoch_utc + k * step_s`. The step index is the identity of a step and seeds its random samples, so a step recomputed anywhere gives the same result.
- In simulation there is no shared ticking clock: the Run Manager partitions the window into steps and the Orchestrator only supplies the time base. Plan entries are matched to a step by time interval (`start <= t < end`).
- Emulation (design-only) would add a wall-clock mode with a speed factor; it is not part of the simulation contract.
- Every event and stored result carries `sim_time_utc`, `step_index` and `run_id`.

**Fault schema** (versioned, stored with the scenario)

| Field | Meaning |
|---|---|
| `fault_id` | Unique id |
| `type` | `node_down`, `link_down`, `carrier_down`, `degradation_db` (extra loss), `capacity_factor` (0..1), `power_limit_w` |
| `target` | Asset id, link id, carrier id or region, validated against the scenario design |
| `start_utc`, `end_utc` | Active interval, start inclusive and end exclusive |
| `parameters` | Type-specific values (dB, factor, watts) |
| `source` | `user` or `generated` (with seed) |

A fault is active at a step if `start <= t < end`; no state is carried between steps. Effects: `node_down` and `link_down` make every carrier path through that node or link unavailable, and the E2EPS uses the first listed backup path whose nodes and links are all available, otherwise reports the carrier unavailable (ADR-E2EPS-015). `degradation_db` is added to the hop impairments. `capacity_factor` and `power_limit_w` scale the asset's capacity or power budget before the hard-constraint checks.

## Consequences

- Steps remain independent and reproducible from time and seed alone.
- Fault validity is checkable in the pre-run validation (targets exist, intervals inside the window).
- Faults that depend on earlier events (cascading failures, recovery time) are out of scope.

## Alternatives Not Selected

- A shared ticking clock owned by the Orchestrator: needed only for emulation and would couple steps.
- Faults as stateful processes: conflicts with ADR-E2EPS-012.

## Traceability

ADR-E2EPS-012, 015, 016; C4 `e2eps_run_workflow`; issue #5.
