# ADR-E2EPS-030: Asset Utilisation KPIs

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Author | Pablo Hinojosa |

## Context

Issue #14 item 6 part 6b adds asset utilisation to the KPIs of ADR-E2EPS-029. It covers satellite and gateway RF power and bandwidth, optical terminal use, and power-limited time. Power-limited time moved here from 6a because it is measured per antenna. The Network State Builder already sums the RF power each transmitting interface allocates (ADR-E2EPS-027), and the scenario already gives each RF antenna a `power_budget_w` and each optical terminal a data rate.

## Decision

All choices below were made with the user.

- **Assets and interfaces.** Every interface of every satellite and gateway in the scenario is an asset, idle ones included, so pooled ratios are not inflated: a satellite's `user` and `feeder` antennas and its `optical` terminal; a gateway's RF antenna (`feeder`) or its optical terminal. User terminals are not assets.
- **Resources and directions:**
  - RF transmit power (W) against `power_budget_w`;
  - RF bandwidth (Hz), transmit and receive separately, against a new optional `RfAntenna.available_bandwidth_hz`. Without it, only the used bandwidth is reported and the utilisation is NaN;
  - optical throughput (bit/s), transmit and receive separately, against `data_rate_bps × count`. Receivers have no power budget, so receive covers bandwidth and optical throughput only.
- **What the plan allocates.**
  - RF power and bandwidth follow the plan's primary paths at every scheduled step, whether the link is up or not, because the resource is reserved. Backups only replace a failed primary, as in `rf_power_w`.
  - Power utilisation uses the requested power, so it can exceed 1 when the antenna is over budget.
  - Bandwidth counts each carrier once per interface side, so reusing one carrier on several beams is not double counted: 1 means all available spectrum is occupied.
  - Optical use is the throughput of the terminals whose serving path crosses the interface at that step, as given by the Evaluator.
- **Statistics.**
  - Mean, peak and p95 of used amount and utilisation, over every step of the run (idle steps count as 0).
  - `over_capacity_fraction` is the share of steps an interface uses more than its capacity. For transmit power, this is the power-limited time.
- **Levels.** One record per interface, per node (its interfaces pooled) and per node kind (satellites or gateways, pooled across the constellation), each per direction and resource.
  - Pooling uses the ratio of sums: total used / total capacity at each step, over the interfaces with a known capacity.
  - The pooled over-capacity fraction is the share of steps in which any pooled interface is over its capacity.
  - A capacity of 0 makes the utilisation NaN.
- **Code.**
  - `src/e2eps/kpi/asset.py` is pure numpy: (steps, members) use and (members,) capacity.
  - `src/e2eps/kpi/usage.py` is the adapter that builds `UsageSeries` from the plan schedules, the Evaluator's `TerminalPerformance` and the scenario.
  - `KpiReport.assets` holds the `AssetReport` when `kpi_report` is given the series.

## Alternatives Not Selected

- **Delivered power (after scaling):** never exceeds 1, so overload would only show in power-limited time.
- **Only served carriers count:** hides resources the plan reserves while a link is down.
- **Bandwidth summed per beam:** measures aggregate rather than occupied spectrum, and exceeds 1 with reuse.
- **Statistics over active steps only:** overstates use of assets that are idle part of the run.
- **Mean of per-interface ratios:** weights a small antenna the same as a large one.

## Consequences

- Item 7 passes every entry's `TerminalPerformance` with its schedule to `asset_usage` and the result to `kpi_report`.
- Scenarios should give `available_bandwidth_hz` to get bandwidth utilisation.
- Computed co-frequency interference, later, can reuse the per-interface carrier masks.

## Traceability

Related to ADR-E2EPS-016, 025, 027 and 029. Issue #14, item 6 (part 6b).
