# ADR-E2EPS-039: Optical link capacity sharing and terminal count

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Author | Pablo Hinojosa |

## Context

Optical hops (ISLs and optical feeder links) carry RF carriers as transport (TDD A26). Until now:
- each path's capacity was capped at the lower `data_rate_bps` of the hop's two terminals (ADR-E2EPS-025, 027), but carriers sharing the same optical link were not limited together, so the sum of their throughput could exceed the link's data rate;
- asset utilisation pooled an optical terminal as `data_rate_bps × count` (ADR-E2EPS-030), which hid an overloaded link behind spare terminals;
- the Constraint Validator (ADR-E2EPS-033) checked neither the number of simultaneous optical peers per node nor the load on an optical link.

A laser terminal points at one peer at a time, so `count` is the number of simultaneous optical neighbours, and each link has its own data rate. The user chose to fix the gap in PR #21 with both a validator flag and a proportional cut at evaluation, with capacity counted per link.

## Decision

- **Optical link:** one direction of a laser link between two nodes. Its capacity is the lower `data_rate_bps` of its two terminals (`optical_capacity_bps` in `scenario/adaptor.py`).
- **Terminal count:** `count` limits the number of distinct peers a node links to at the same step. A pair linked in both directions uses one terminal at each end.
- **Validator:**
  - tier 1 (geometry) rejects a node whose primary paths link it to more peers than its `count` (rule `optical_terminal_count`);
  - tier 2 flags an optical link whose routed primary demand exceeds its capacity (rule `optical_capacity`). Each terminal counts once per link, at its demand;
  - tier 2 is renamed from "power" to "budget", since it now holds RF power and optical capacity budgets.
- **Evaluator:** after the per-entry evaluation and carrier contention, `share_optical_capacity` (`pipeline/optical.py`) applies the pure cut of `e2eps_perf.transport`:
  - each link's load is the sum of the throughput of the terminals whose serving path crosses it;
  - each link's factor is `min(1, capacity / load)`, and each flow takes the smallest factor over its links, in one pass;
  - throughput, goodput and airtime fraction are scaled; capacity, delay, serving path and reason code are unchanged;
  - capacity freed by the cut is not redistributed, and optical queueing and priorities are not modelled.
- **Asset utilisation:** optical use is reported per plan link at both ends (port `optical:<peer>`) against the link's capacity. Idle optical terminals are no longer listed.

This amends the per-path-only cap of ADR-E2EPS-025 and 027, the `data_rate × count` pool of ADR-E2EPS-030 and the tiers of ADR-E2EPS-033.

## Consequences

- The sum of throughput over an optical link never exceeds its data rate, and its utilisation stays at or below 1.
- An overloaded link is visible before the run, as a tier 2 flag, and after it, as cut throughput.
- The cut is proportional and conservative: a flow cut on one link frees capacity on its other links that other flows do not reuse, so throughput can be slightly underestimated in multi-link congestion.
- The frontend shows the "budget" tier name and per-link optical ports without other changes.

## Alternatives Not Selected

- **Validator flag only:** keeps evaluation results physically impossible.
- **Cut only:** hides the overload from the planner until a run.
- **Pool `data_rate × count` per node:** a laser terminal cannot split its rate across peers.
- **Max-min fair (water-filling) sharing:** more exact but iterative; not needed for the demo.

## Traceability

- ADR-E2EPS-025, 027, 030, 033; TDD assumptions A21, A24 and A26.
- Issue #18, PR #21.
- Code: `libs/e2eps-perf/src/e2eps_perf/transport.py`, `src/e2eps/pipeline/optical.py`, `src/e2eps/validation/optical.py`, `src/e2eps/kpi/usage.py`.
