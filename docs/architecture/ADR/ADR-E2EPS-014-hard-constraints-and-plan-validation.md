# ADR-E2EPS-014: Hard Constraints, Plan Validation Tiers and Violation Observability

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

A plan must be checked against constraints before and during evaluation. Some constraints can be checked from the plan and a constraint catalogue alone, without geometry or link budgets. Others need positions or transmit power. Delay, throughput, availability and capacity are performance measures, not validity conditions.

## Decision

**Hard vs soft**
- **Hard constraints** (spectrum, capability, payload limits, power, regulatory limits, structure) decide whether a plan is allowed.
- **Soft metrics** (delay, throughput, availability, capacity) are KPIs measured against the scenario SLA targets. They never invalidate a plan.

**Three validation tiers** (rules in the shared Constraint Rules Library, run by the E2EPS Constraint Validator)

| Tier | When | Needs | Examples |
|---|---|---|---|
| 0 | Before the run | Plan and constraint catalogue only | Frequency, bandwidth, polarisation and optical wavelength within the allocation for the link type, direction and segment (SC, GW, terminal); co-frequency reuse between beams (carriers sharing one beam and channel are allowed, ADR-E2EPS-015); terminal, gateway and payload capability for band, polarisation, link type and modulation; beams per satellite, carriers per beam, bandwidth, ISL terminals and simultaneous links; planned power per beam, carrier and terminal, and satellite total power; every assignment references an existing element; each carrier path is continuous over existing links and nodes, with a valid direction, and every node on it supports the carrier; each carrier's terminal set is allowed on the beam; a user terminal is on at most one active carrier at a time, while gateways may carry many (ADR-E2EPS-022); time tags ordered and inside the window, no double-assigned beam |
| 1 | Before the run, over the whole plan window (reject) | Geometry from the position provider (no link budget) | Line of sight, minimum elevation, visibility of every hop of the carrier path (slew and dwell checks are out of scope: reconfiguration is seamless, ADR-E2EPS-015) |
| 2 | Per step (flag) | Geometry and transmit power | Shared power budget per asset, EIRP and EIRP density, power flux density at the ground, out-of-band emission limits, instantaneous payload power and thermal draw (only if modelled) |

**Behaviour**
- Tier 0 and tier 1 failure: the plan is rejected before the step simulation, with a violation report returned to the Frontend with the reasons (ADR-E2EPS-016). In Mode B the candidate is marked invalid and skipped. A validate-only run is possible.
- Tier 2 violations do not abort the run. Each violation is recorded per step with element, constraint id, measured value, limit and severity. KPIs are still computed for the step and flagged.
- Each plan gets a compliance summary (violations per constraint, per link, per area, per step). Mode B ranking excludes non-compliant plans by default, configurable.
- Violations are observable: the Results & Metrics Publisher emits them as per-step, per-link and per-area metrics for the dashboards.

**Placement**
- The Constraint Rules Library is shared and sits outside the E2EPS, because the Scenario Manager validates on save and the Mission Planner generates only valid plans.
- The constraint catalogue (spectrum allocations, payload limits, terminal and gateway capabilities, regulatory limits) is part of the scenario and is versioned with it.

## Consequences

- Invalid plans fail fast and cost no compute.
- Engineers can see which steps, links and areas break which hard constraint, and ranking is not polluted by non-compliant plans.
- The catalogue is a new scenario input that Systems, Network and RF engineers must provide (assumption to validate).
- Tier 2 rules that need transmit power (PFD) depend on the plan's power fields being present.

## Alternatives Not Selected

- Treat every violation as a run abort: hides where and when a plan breaks.
- Treat SLA targets as hard constraints: mixes validity with performance and makes sweeps return nothing.
- Keep the rules inside the E2EPS: the Mission Planner and Scenario Manager would duplicate them.

## Traceability

ADR-E2EPS-008, 012, 013, 015, 016; C4 `e2eps_components`, `e2eps_run_workflow`, `model_flow`; issue #5.
