# ADR-E2EPS-021: Plan Schema v1 and Step Scheduling Adaptor

| Field | Value |
|---|---|
| Status | Accepted, amended by ADR-E2EPS-022 (signal-flow paths, per-terminal routes, per-hop transmit power) and ADR-E2EPS-028 (interference deltas per node side) |
| Date | 2026-12-14 |
| Author | Pablo Hinojosa |

## Context

ADR-E2EPS-015, 017 and 018 define what a plan carries: carrier IDs, overlapping beams, ordered node paths with backups, terminal sets with contention shares, and an optional interference delta. The Performance & SLA Evaluator (issue #12) takes numpy arrays. A concrete schema and an adaptor between the two are needed before radio values can be built and evaluated.

## Decision

- **Schema.** Pydantic v2 models in `src/e2eps/plan/models.py`, frozen and with unknown fields rejected. A `Plan` has `plan_id`, `design_id` and entries. A `PlanEntry` holds `carrier_id`, `start_utc` and `end_utc`, terminals (`terminal_id`, `share`, `demand_bps`), beams (`beam_id`, optional `power_w`, ordered `paths`) and `interference_mode`.
- **Time.** Entries use timezone-aware UTC datetimes and the interval `[start_utc, end_utc)`, consistent with the fault schema. The run time base (`epoch_utc`, `window_s`, `step_s`) comes from the run job, not from the plan.
- **Hop convention.** `NodePath.nodes` is the shared chain after the access hop. Hop 0 goes from the carrier's terminals to `nodes[0]`, and hop `i` ends at `nodes[i]`, so a path has `len(nodes)` hops (at least 2 nodes).
- **Interference delta.** (Superseded by ADR-E2EPS-028: one rx and tx value per node.) One value in dB per hop for the whole entry interval. Per-step variation is expressed by splitting entries. The delta is required on every path when the mode is `computed_plus_delta` or `delta_only`.
- **Demand.** `demand_bps` sits in the plan entry next to the terminal's `share`, so demand can change per interval.
- **Validation scope.** The schema checks only plan structure:
  - non-empty intervals;
  - unique terminal and beam IDs per entry;
  - shares in [0, 1] and summing to at most 1;
  - delta length matching the hop count;
  - no overlapping entries for one carrier ID.

  Checks against the scenario catalogue (design, beam and node IDs exist) and the window are left to the Constraint Validator.
- **Adaptor.** `schedule_plan` in `src/e2eps/plan/adaptor.py` maps each entry to the step indices inside its interval and flattens its paths into serving priority order: beams in plan order, and within a beam the primary path then its backups. Each path gets a regeneration mask (from the regenerative node set passed in by the caller) and a delta array. Entries with no step in the window are skipped and logged.

## Alternatives Not Selected

- Offsets in seconds from the epoch: a plan would then depend on the run job.
- A full step-by-hop delta matrix per entry: heavier to author, and splitting entries gives the same result.
- Demand in the scenario terminal definition: it could not change between plan intervals.
- Catalogue checks in the schema: they would couple the plan model to the scenario model.

## Consequences

- The Network State Builder fills carrier, noise and interference power per scheduled path and step. The Evaluator then runs `evaluate_path` and `evaluate_carrier` on the flattened priority list. Availability is the OR over all paths, and the first available path serves.
- With several terminals, the access hop differs per terminal. How it is reduced to one value per carrier path is decided with the Network State Builder.

## Traceability

ADR-E2EPS-015, 017, 018; issue #12.
