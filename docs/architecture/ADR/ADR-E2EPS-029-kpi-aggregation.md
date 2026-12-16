# ADR-E2EPS-029: KPI Aggregation

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Author | Pablo Hinojosa |

## Context

Issue #14 item 6 turns the per-step outputs of the Evaluator (ADR-E2EPS-023, 024) into KPIs per terminal, per carrier and for the run. Together with the user we agreed the base KPIs (availability, throughput, delay, capacity, loss, goodput) and an extra industry set: link quality, MODCOD use, outages, path switches, jitter, demand satisfaction, volume, utilisation and fairness. Asset utilisation (power and bandwidth of satellites and gateways, optical terminals) and power-limited time are part 6b and get their own decision.

## Decision

- **Pure module, thin edge.**
  - `src/e2eps/kpi/stats.py` holds generic numpy statistics: masked percentiles and means, outage runs, switch count, step-to-step change, Jain's index.
  - `src/e2eps/kpi/service.py` holds `ServiceGroup` (per-step arrays, shape (steps, members)) and `service_kpis`.
  - `src/e2eps/kpi/report.py` holds the pydantic `KpiReport`, with records per terminal, per carrier and for the run.
- **One computation for every level.** A group is one terminal, the terminals of one carrier, or all terminals of the run (`concat_groups`). Arrays are run-length; a `scheduled` mask marks the steps where a terminal is in the plan. Unscheduled steps are left out of every KPI. Item 7 assembles the arrays.
- **Evaluator outputs.** `CarrierPerformance` and `TerminalPerformance` now also carry the serving path's `sinr_db`, `margin_db` and `modcod_index` (NaN and -1 when unserved).
- **Statistics** (user choices):
  - Percentiles p5, p50, p95 and p99 for throughput, delay, SINR and margin; the list can be configured.
  - Throughput counts unserved scheduled steps as 0. Delay, SINR, margin, MODCOD, capacity and spectral efficiency use served steps only.
  - Availability is reported twice: `available_fraction` (served terminal-steps over scheduled ones) and `demand_met_fraction` (throughput at least demand).
- **KPI definitions.** These are the definitions agreed with the user; the details marked *assumption* are mine.
  - *Throughput* is the group's summed throughput per step over steps with any terminal scheduled. *Goodput* is the same after loss.
  - *Outage*: a run of consecutive scheduled steps in which no member is served, so resolution is one step. Reported as count, mean and maximum duration, and MTBO = available time / outage count (`inf` without outages). Unscheduled steps end a run.
  - *Jitter*: delay p99 - p50, plus the mean absolute delay change between consecutive served steps.
  - *Path switches*: changes of serving path between consecutive served steps, skipping outages. *Backup fraction*: served steps on a backup path (assumption: over served time).
  - *Spectral efficiency*: serving-path capacity / carrier occupied bandwidth, averaged over served steps (link efficiency at the serving MODCOD).
  - *MODCOD fraction*: share of served steps per MODCOD index. An index outside the table is an error.
  - *Demand satisfaction*: served throughput volume / demand volume. *Unmet demand*: summed shortfall times step. *Delivered volume*: goodput times step. *Loss rate*: 1 - delivered / throughput volume. A demand of 0 counts as met (assumption).
  - *Utilisation* (carrier): airtime the served terminals' demand needs at their capacity, `sum(demand / capacity)`, mean and peak over steps with service. It can exceed 1 (overload).
  - *Fairness*: Jain's index of the terminals' demand satisfaction, for terminals with demand.
- **Undefined values.** A KPI that cannot be defined at a level is `None`: MODCOD fractions and utilisation at run level (tables and carriers differ), and fairness per terminal. Statistics without samples are NaN. JSON writes NaN and infinity as the `NaN` and `Infinity` constants (pydantic `ser_json_inf_nan="constants"`; the pinned pydantic 2.5.3 has no string mode). Strict JSON parsers reject these tokens, but pydantic and Python `json` read them back, so the report round-trips. Writing `null` was rejected because it loses the difference between "undefined" (NaN), "no outage" (infinite MTBO) and "not applicable" (`None`).

## Alternatives Not Selected

- **Pydantic models throughout:** slower and harder to vectorise; the user chose a pure module.
- **Separate code per level:** duplicates the definitions; one group computation keeps terminal, carrier and run consistent.
- **Delay with unavailable steps as infinite:** every percentile above the outage share would be infinite.

## Consequences

- Item 7 must build run-length `ServiceGroup`s per carrier, with the scheduled mask, from the entries of the plan.
- The Results Publisher (#8) can serialise `KpiReport` directly.
- Part 6b adds asset utilisation and power-limited time on antennas, which use the Network State Builder's power and the scenario budgets.

## Traceability

Related to ADR-E2EPS-015, 017, 019, 020, 023, 024 and 027. Issue #14, item 6 (part 6a).
