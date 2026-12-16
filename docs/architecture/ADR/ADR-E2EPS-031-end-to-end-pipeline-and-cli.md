# ADR-E2EPS-031: End-to-End Pipeline Entry Point and CLI

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Author | Pablo Hinojosa |

## Context

Issue #14 item 7 joins the components of items 1 to 6 into one call: plan, scenario and time base in; per-step results, reason codes and KPIs out, with a golden scenario test. The parts exist as separate functions:

- `schedule_plan`;
- the position provider (ADR-E2EPS-026);
- `rf_power_w` and `build_entry_inputs` (ADR-E2EPS-027);
- the Evaluator (ADR-E2EPS-023, 024);
- `kpi_report` and `asset_usage` (ADR-E2EPS-029, 030).

What is missing is the run-length assembly of each carrier's entries, since terminals can change between entries, and a way to run the whole chain.

## Decision

All choices below were made with the user.

- **Signature.** `run_simulation(plan, scenario, time_base, *, position_provider=None, percentiles=DEFAULT_PERCENTILES) -> SimulationResult` in `src/e2eps/pipeline/run.py`. Without a provider it uses the in-process `keplerian_provider`; any `PositionProvider` can be passed, for example a gRPC Orbit Model client later.
- **Order of work:**
  1. reference checks;
  2. step offsets;
  3. `schedule_plan`;
  4. `rf_power_w` once per run;
  5. per entry: `build_entry_inputs`, `evaluate_path`, `evaluate_carrier` and `evaluate_terminals`;
  6. run-length assembly per carrier;
  7. `asset_usage`;
  8. `kpi_report`.
- **Reference checks.** `reference_errors` lists every entry whose carrier is not in the scenario, whose terminal is not a user terminal, or whose path names unknown nodes. `run_simulation` raises one `ValueError` with all of them. A plan with no entry inside the window is also rejected. The full Constraint Validator stays on the roadmap.
- **Output, per carrier.** A `CarrierRun` holds:
  - `terminal_ids`, the columns: every terminal of any of its entries, in order of first appearance;
  - `entry_index` (steps,), -1 when idle;
  - a `scheduled` mask (steps, terminals);
  - `demand_bps`;
  - a run-length `TerminalPerformance`.
- **Fill values.** Unscheduled terminal-steps take fixed fill values (`UNSCHEDULED_FILL`) and the new reason code `ReasonCode.NOT_SCHEDULED = 5`:
  - no serving path (-1);
  - 0 capacity, airtime, throughput and goodput;
  - NaN loss, delay, SINR and margin;
  - MODCOD -1;
  - not available.
  KPIs already exclude them through the scheduled mask, and `CarrierRun.reason_counts()` counts scheduled steps only.
- **Result.** `SimulationResult(time_base, offsets_s, carriers, assets, kpis)` holds Python objects: numpy arrays plus the pydantic `KpiReport`. Only the `KpiReport` is serialised for now. JSON or columnar output of the per-step arrays is left to the Results & Metrics Publisher (#8).
- **CLI.** `python -m e2eps run --plan P --scenario S --time-base T [--out report.json] [--percentiles ...] [-v]`:
  - loads the three JSON files with the pydantic models;
  - writes the `KpiReport` JSON to `--out`;
  - prints one summary line for the run and one per carrier (availability, mean throughput, reason counts);
  - returns 2 with a message on stderr for unreadable or invalid inputs.
- **Golden test.** A two-satellite pass over two terminals, an RF gateway and an optical ground station, in `tests/pipeline/golden/`. It exercises:
  - an optical feeder and ISL backup path;
  - a switch to the backup when sat1's phased-array scan limit is exceeded;
  - a return link down at low elevation;
  - a power-limited user antenna;
  - a terminal leaving its carrier;
  - a `delta_only` entry.

  The test compares the KPI report with the committed snapshot `kpi_report.json` (relative tolerance 1e-9, NaN equal to NaN) and checks invariants:
  - throughput ≤ demand;
  - goodput ≤ throughput;
  - nothing served when unscheduled;
  - airtime ≤ 1.

  `E2EPS_UPDATE_GOLDEN=1` regenerates the snapshot.
- **Cleanup.** `schedule_plan` no longer takes `regenerative_nodes`, and `PathTopology.regenerates_after` is removed. The Network State Builder takes regeneration from the scenario (`regeneration_mask_for`).

## Alternatives Not Selected

- **Per-entry output only:** pushes the assembly onto every consumer, and KPIs need run-length series anyway.
- **Omitting unscheduled steps rather than filling them:** breaks the common (steps, terminals) shape across carriers.
- **Reusing an existing reason code for unscheduled steps:** would mix planning gaps with link failures in diagnostics.
- **Serialising every array now:** the format belongs to the Results Publisher (#8).
- **Invariant-only golden test:** would not catch silent numeric regressions.
- **No CLI:** the pipeline could only be run from Python.

## Consequences

- One call evaluates a plan end to end. The Run Manager can later split the step range and cache per-step results behind the same signature.
- Changing physics or KPI definitions changes the golden snapshot. Regenerate it intentionally and review the diff.
- The production image can call `python -m e2eps run` with mounted inputs.

## Traceability

Related to ADR-E2EPS-016, 021, 023, 026, 027, 028, 029 and 030. Issue #14, item 7.
