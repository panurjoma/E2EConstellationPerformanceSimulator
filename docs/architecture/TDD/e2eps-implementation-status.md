# E2EPS Implementation Status (handoff)

Single source for picking up implementation work from a new session. It is updated in the same commit as every implementation change (see `.github/copilot-instructions.md`, Git workflow). Design detail lives in the ADRs and the [TDD](e2eps-tdd.md); this file records only where the implementation stands and what comes next.

| Field | Value |
|---|---|
| Last updated | 2026-12-16 |
| Active issue | #14 Implement the E2EPS core pipeline (plan to KPIs) |
| Active branch | `14-implement-e2eps-core-pipeline` (from `main` at `0a7015f`) |
| Open PR | #15 (closes #14). Do not open another PR until it is merged. |
| Previous | #11 merged (closes #7 and #12): library, evaluator core, plan schema |
| Validation | `make e2eps-check` in CI; locally `PYTHONPATH=src:libs/e2eps-perf/src` with the shared venv (`ruff`, `mypy`, `pytest`) |

## Resume here

1. Read this file, then ADR-E2EPS-021 and 022 (plan schema), 017 (transparent and regenerative) and 016 (pipeline and coupling).
2. Run `git fetch` and `gh pr list --state open`, then check out `14-implement-e2eps-core-pipeline`.
3. All items of **Issue #14 scope** below are done; once its PR is merged, continue with **Roadmap after #14**, asking the user which item first. Otherwise continue with the first unchecked item. Do not work outside that list without asking the user. Tick the item, and update this file, in the same commit that completes it.
4. Validate locally with the shared venv:

   ```sh
   export PYTHONPATH=src:libs/e2eps-perf/src
   /home/sesadm/arc/.venv/bin/ruff format src tests
   /home/sesadm/arc/.venv/bin/ruff check src tests
   /home/sesadm/arc/.venv/bin/mypy --config-file=mypy.ini src tests
   /home/sesadm/arc/.venv/bin/pytest -q tests --cov=e2eps
   ```

   The library has its own checks: run the same tools on `libs/e2eps-perf/src libs/e2eps-perf/tests`. CI runs `make e2eps-check`.

**Tooling notes**
- `gh` must be logged in as `panurjoma`.
- Push with `git -c "credential.helper=!gh auth git-credential" push`.
- `gh pr view` and `gh pr edit` fail with a Projects-classic GraphQL error, so use `gh api repos/panurjoma/E2EConstellationPerformanceSimulator/pulls/N` instead.
- Check CI with `gh api repos/panurjoma/E2EConstellationPerformanceSimulator/commits/<sha>/check-runs`, giving the real SHA rather than `HEAD`, because `HEAD` resolves to `main`.

## Target

Generate performance data from a plan:

1. plan;
2. step schedule;
3. per-hop radio state;
4. path and carrier performance;
5. terminal throughput;
6. KPIs;
7. Results Publisher;
8. demo frontend.

The order is bottom-up: inner components first (ADR-E2EPS-019, 020).

## Done

| Component | Code | Tests | Decision |
|---|---|---|---|
| Performance library: units, SINR, transparent and regenerative combination, MODCOD and margin, throughput, delay, availability, contention, diagnostics | `libs/e2eps-perf/src/e2eps_perf/` | `libs/e2eps-perf/tests/` (100% coverage) | ADR-E2EPS-017, 019, 020 |
| Evaluator core: `evaluate_path`, `evaluate_carrier` and `evaluate_terminals` (#14 item 1). See the details below the table. | `src/e2eps/evaluator/`, `e2eps_perf.contention.share_airtime` | `tests/evaluator/`, `libs/e2eps-perf/tests/test_contention.py` | ADR-E2EPS-015, 017, 023, 024 |
| Plan schema (pydantic, structural checks), `schedule_plan` and `node_power_w`. See the details below the table. | `src/e2eps/plan/` | `tests/plan/` | ADR-E2EPS-021, 022 |
| Scenario catalogue and adaptor (#14 item 2). See the details below the table. | `src/e2eps/scenario/` | `tests/scenario/` | ADR-E2EPS-024, 025 |
| Position provider and hop geometry (#14 item 3). See the details below the table. | `src/e2eps/geometry/`, `src/e2eps/position/` | `tests/geometry/`, `tests/position/` | ADR-E2EPS-026 |
| Network State Builder and link budget (#14 item 4). See the details below the table. | `src/e2eps/link/`, `src/e2eps/network/`, `PathInputs.capacity_cap_bps` | `tests/link/`, `tests/network/` | ADR-E2EPS-027 |
| KPI aggregation, asset utilisation and power-limited time (#14 item 6b). | `src/e2eps/kpi/asset.py`, `kpi/usage.py`, `KpiReport.assets`, `RfAntenna.available_bandwidth_hz` | `tests/kpi/` | ADR-E2EPS-030 |
| KPI aggregation, service KPIs (#14 item 6a). See the details below the table. | `src/e2eps/kpi/`, serving SINR, margin and MODCOD in `evaluator/` | `tests/kpi/`, `tests/evaluator/` | ADR-E2EPS-029 |
| Plan interference deltas (#14 item 5). See the details below the table. | `src/e2eps/interference/`, `plan/models.py`, `network/state.py` | `tests/interference/`, `tests/plan/`, `tests/network/` | ADR-E2EPS-028 |
| End-to-end pipeline and CLI (#14 item 7). See the details below the table. | `src/e2eps/pipeline/`, `src/e2eps/cli.py`, `src/e2eps/__main__.py`, `ReasonCode.NOT_SCHEDULED` | `tests/pipeline/` (golden scenario in `tests/pipeline/golden/`), `tests/test_cli.py` | ADR-E2EPS-031 |

**Evaluator details**
- `evaluate_path`: the worst segment sets SINR, MODCOD and margin; capacity is the bottleneck; outputs include `base_delay_s`, delay and the reason code.
- `evaluate_carrier`: per terminal, the first available path serves.
- `evaluate_terminals`: airtime share at each terminal's own capacity, with per-terminal M/M/1 queueing.
- Packet loss: `PathInputs.node_loss` (one probability per node, default 0) gives the path loss `1 - prod(1 - node_loss)`. The serving path's loss gives `loss_rate`, and `goodput_bps = throughput * (1 - loss)` (ADR-E2EPS-024).

**Plan schema and adaptor details**
- Paths list nodes in signal-flow order, with one route per terminal (primary path, then backups) and a transmit power per hop.
- `schedule_plan` maps entries to step indices, ordering each terminal's paths as beams first, then primary and backups.
- `node_power_w` gives the per-node power sum, which couples gateways and satellites.

**Scenario catalogue details**
- Node subtypes:
  - user terminals: `fixed_dish`, `fixed_phased_array`, `maritime_mobile` (with `motion`);
  - gateways: `rf_gateway`, `optical_ground_station`;
  - satellites: transparent or regenerative, with `user_antenna`, `feeder_antenna` and `optical_terminal`.
- `RfAntenna` (dish or phased array, with scan loss) and `OpticalTerminal` (power budget against receiver sensitivity, data rate caps the carrier).
- `LinkClass` follows from the two node kinds and sets the technology; fixed `LinkImpairment` per class (rain, atmospheric, C/I for RF only).
- Adaptor: `hop_link`, `path_links`, `regeneration_mask_for` (regenerative payload or technology change), `impairment_loss_db`, `node_loss`, `link_settings`.

**Position provider details**
- `PositionProvider`: `(node_ids, *, offsets_s) -> NodeStates` (ECEF and boresight (steps, nodes, 3), `is_ground`). `keplerian_provider(scenario, *, epoch_utc)` is the in-process implementation; the Orbit Model can replace it.
- WGS-84 ellipsoid; circular unperturbed orbits rotated by GMST; maritime terminals by rhumb-line dead reckoning.
- `path_geometry(states, *, grazing_altitude_m=0)` gives `HopGeometry`: distance, elevation from the ground end (NaN for ISLs), tx/rx off-axis (scan) angles, line of sight. Minimum elevation is not applied here; item 4 uses it for `hop_up`.
- Shared scenario test fixtures moved to `tests/conftest.py`.

**Network State Builder details**
- `link/budget.py`: FSL, scan loss, power scale, EIRP, `C/T`, `N/T = k Rs`, fixed C/I, optical received power.
- `network/state.py`: `rf_power_w(schedules, *, scenario, step_count)` per (node, user|feeder) antenna; `path_power_scale`; `build_path_inputs(path, *, scenario, carrier_id, geometry, power_scale, offered_bps, interference_w=0)`; `build_entry_inputs(schedule, *, scenario, provider, offsets_s, rf_power)` returns `PathInputs` per terminal per path.
- RF powers are in W/K (referred to receiver temperature): any interference must be in the same units (`interference_w`).
- Optical hops: carrier `inf`, noise 0, `capacity_cap_bps` = lower data rate; always their own regenerative segment.
- Scenario field `isl_grazing_altitude_m` (default 0 m).

**KPI details**
- `ServiceGroup` (steps, members) arrays plus a `scheduled` mask; `service_group(TerminalPerformance, *, demand_bps, bandwidth_hz, scheduled)`; `concat_groups` for the run.
- `service_kpis(group, *, step_s, q, modcod_count, airtime)` returns `ServiceKpis`; `kpi_report([CarrierSeries], *, step_s, q)` returns the pydantic `KpiReport` (run, carriers, terminals).
- Definitions are in ADR-E2EPS-029. `None` marks KPIs undefined at a level; JSON writes NaN and inf as the `NaN`/`Infinity` constants (pydantic 2.5.3 has no string mode).
- Item 7 assembles run-length groups per carrier from the plan entries (terminals can change between entries).
- Assets: `asset_usage(schedules, *, performances, scenario, step_count)` returns one `UsageSeries` per satellite and gateway interface, direction and resource; pass it as `kpi_report(..., assets=...)`. Definitions are in ADR-E2EPS-030.

**Interference details**
- Per carrier and node (user correction): the deltas live in the paths of a plan entry, which is one carrier, so carriers never share values, and the rx delta also depends on the incoming link. A link shared by paths of one carrier must have the same deltas (`_check_shared_links`, like `tx_power_w`).
- Plan schema: `NodePath.interference` holds one `NodeInterference(rx_db, tx_db)` per node (both optional, >= 0). The first node has no rx side and the last no tx side. Required on every path in `computed_plus_delta` and `delta_only`.
- `NodePath.link_deltas_db` and `plan_deltas_db(path)`: hop i takes node i's tx and node i+1's rx; NaN when absent (`PathTopology.tx_delta_db`, `rx_delta_db`).
- `interference/delta.py`: `delta_degradation`, `plan_delta_interference_w` (`I = N (10^(Δ/10) - 1)` per side, summed) and `combine_interference` (flags per mode).
- `network/state.py`: `check_optical_deltas` rejects deltas on optical hops; `build_path_inputs(..., interference_mode=COMPUTED, interference_w=0)` adds fixed C/I always, plus the computed term and/or plan deltas per mode; `build_entry_inputs` passes the entry's mode.
- Computed co-frequency interference is deferred (user choice): `computed` adds nothing from the plan, and `computed_plus_delta` equals `delta_only` for now.

**Pipeline details**
- `run_simulation` returns `SimulationResult(time_base, offsets_s, carriers, assets, kpis)`; each `CarrierRun` has `terminal_ids`, `entry_index`, `scheduled`, `demand_bps`, a run-length `TerminalPerformance` and `reason_counts()`.
- `reference_errors` / `check_references` reject unknown carriers, non-user-terminal terminals and unknown path nodes; a plan with no entry in the window raises.
- `schedule_plan` no longer takes `regenerative_nodes`; regeneration comes from the scenario.
- Golden snapshot: `tests/pipeline/golden/kpi_report.json`; regenerate with `E2EPS_UPDATE_GOLDEN=1 pytest tests/pipeline/test_pipeline_golden.py` and review the diff.
- CLI: `python -m e2eps run --plan P --scenario S --time-base T [--out report.json] [--percentiles ...] [-v]`.

## Issue #14 scope (binding checklist, in order)

The source of truth is issue #14; this list mirrors it.

- [x] 1. **Per-terminal evaluator.** Run `evaluate_path` and `evaluate_carrier` per terminal. Carrier contention is an airtime fraction: `fraction * C_terminal`, capped at demand, with unused airtime reused. Includes per-node packet loss and goodput (ADR-E2EPS-024, added at the user's request).
- [x] 2. **Minimal scenario catalogue** (pydantic).
  - Nodes: kind (`user_terminal`, `gateway`, `satellite`), power budget, antenna gain, G/T, regenerative flag, `loss_rate` in [0, 1] (default 0, ADR-E2EPS-024).
  - Carriers: frequency, bandwidth, roll-off, MODCOD table.
  - Added with the user: node subtypes, RF and optical interfaces, link technology per hop, and fixed impairments per link class (ADR-E2EPS-025).
- [x] 3. **Position provider.** Minimal in-process version:
  - Circular Keplerian satellites, fixed ground nodes, and maritime terminals moving at constant speed and heading.
  - Per step and hop: distance, elevation and line of sight.
  - Behind an interface so the Orbit Model can replace it.
  - WGS-84 ellipsoid, no orbit perturbations (user choice, ADR-E2EPS-026).
- [x] 4. **Network State Builder and a simple link budget.**
  - EIRP from `tx_power_w`, scaled down when `node_power_w` exceeds the budget.
  - FSPL, G/T, phased-array scan loss, and the fixed rain and atmospheric loss per link class. The fixed C/I is added to I.
  - Optical hops: power budget against receiver sensitivity and maximum range. The evaluator treats an optical segment as capped at the terminal data rate, without MODCOD (ADR-E2EPS-025).
  - Use `regeneration_mask_for` for `regenerates_after`.
  - Fills carrier, noise, distance and `node_loss` in `PathInputs`; `hop_up` is False without line of sight or below minimum elevation.
  - Agreed with the user (ADR-E2EPS-027):
    - noise from G/T: N = k T Rs with the symbol rate Rs = bandwidth / (1 + roll-off) (corrected with the user: `bandwidth_hz` already includes roll-off);
    - a node over its power budget scales all its carriers down by budget / total;
    - optical hops are up or down, and their data rate caps carrier capacity through an optional per-hop cap in `PathInputs` (no MODCOD or SINR);
    - ISL grazing altitude is a scenario field, default 0 m;
    - no pointing loss or Doppler on RF hops for now.
- [x] 5. **Interference Evaluator, simple version.** Scope narrowed with the user to the plan deltas (ADR-E2EPS-028): a predefined delta per carrier and node of the path, on its rx and tx sides, applied only to RF receivers (rejected on optical hops) and combined per `interference_mode`. Computed co-frequency interference is deferred to the roadmap.
- [x] 6. **KPI aggregation.** Per carrier and per terminal: availability %, mean and percentile throughput, delay percentiles, capacity, loss and goodput; plus run totals.
  - Agreed with the user (to record in ADR-E2EPS-029):
    - percentiles p5, p50, p95 and p99 for both throughput and delay;
    - unavailable steps count as 0 in throughput statistics and are excluded from delay statistics;
    - availability is reported twice: link available (a path is up) and demand met;
    - output from a pure numpy/dict module, with a thin pydantic result model at the edge.
  - Extra KPIs agreed with the user (industry set), implemented as 6a then 6b:
    - 6a (done, ADR-E2EPS-029; power-limited time moved to 6b because it is per antenna), service KPIs per carrier and terminal, plus run totals:
      - SINR and link-margin distribution;
      - MODCOD distribution and spectral efficiency (capacity / occupied bandwidth);
      - outage events: a run of consecutive unavailable steps (resolution = step), giving count, mean and maximum duration, and MTBO = available time / outages;
      - path switches and share of time on a backup path;
      - jitter: p99 - p50 delay and the mean absolute step-to-step delay change;
      - demand satisfaction (served / demand) and unmet demand volume;
      - delivered data volume;
      - capacity utilisation (offered / capacity), mean and peak;
      - fairness: Jain index of served / demand per carrier and over the run;
      - power-limited time (share of steps an antenna exceeds its budget).
    - 6b (done, ADR-E2EPS-030), asset utilisation for satellites and gateways, plus power-limited time per antenna:
      - RF power: allocated / `power_budget_w`;
      - RF bandwidth: summed distinct carrier bandwidth / new optional `RfAntenna.available_bandwidth_hz` (used bandwidth only when absent);
      - tx and rx reported separately;
      - optical terminals: carried throughput / data rate;
      - mean, peak and p95, per antenna, per node and constellation-wide.
- [x] 7. **End-to-end entry point.** Plan, scenario and time base in; per-step arrays, KPIs and reason codes out. Covered by a golden scenario test.
  - Agreed with the user (ADR-E2EPS-031): `run_simulation(plan, scenario, time_base, *, position_provider=None, percentiles)` with the Keplerian provider by default; run-length output per carrier with a scheduled mask; new reason `NOT_SCHEDULED`; Python objects out (array JSON deferred to #8); golden scenario with a committed snapshot plus invariant checks; a CLI (`python -m e2eps run`).

## Roadmap after #14

1. **Computed co-frequency interference** (deferred from #14 item 5): co-frequency carriers at the same receiver add to I, with antenna discrimination; fills the computed term of ADR-E2EPS-028.
2. **Constraint Validator:**
   - tier 0: catalogue references, bands, one carrier per user terminal;
   - tier 1: geometry;
   - tier 2: power budget from `node_power_w`.
3. **Run Manager**, with the step cache and parallel steps.
4. **Results & Metrics Publisher** (#8).
5. **Scenario Generator** (#9).
6. **React demo frontend** (#10).

## Open questions

- Orbit Model: gRPC service or in-process (unanswered).
- Scenario model fields and the realistic range table for generated values (#9).

## Conventions to remember

- Pure numpy functions with keyword-only parameters. Pydantic only at the adaptor edge. Private functions are tested.
- Hop axis last; linear powers. An unavailable hop has SINR 0. Reason codes come from `e2eps_perf.diagnostics.ReasonCode`.
- One open PR at a time; commit each self-contained change with the Copilot trailer.
