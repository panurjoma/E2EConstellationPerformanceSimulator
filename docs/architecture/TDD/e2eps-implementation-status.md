# E2EPS Implementation Status (handoff)

Single source for picking up implementation work from a new session. It is updated in the same commit as every implementation change (see `.github/copilot-instructions.md`, Git workflow). Design detail lives in the ADRs and the [TDD](e2eps-tdd.md); this file records only where the implementation stands and what comes next.

| Field | Value |
|---|---|
| Last updated | 2026-12-16 |
| Active issue | #16 Implement a simple E2EPS Constraint Validator (references, geometry, power budgets) |
| Active branch | `16-simple-constraint-validator` (from `main` at `042aa55`) |
| Open PR | #17 (closes #16). Do not open another PR until it is merged. |
| Previous | #15 merged (closes #14): core pipeline from plan to KPIs and CLI; #11 merged (closes #7 and #12) |
| Validation | `make e2eps-check` in CI; locally `PYTHONPATH=src:libs/e2eps-perf/src` with the shared venv (`ruff`, `mypy`, `pytest`) |

## Resume here

1. Read this file, then ADR-E2EPS-014 (constraint tiers), 031 (pipeline), 032 (in-process positions) and 033 (validator).
2. Run `git fetch` and `gh pr list --state open`, then check out `16-simple-constraint-validator`.
3. Issue #16 is complete; once its PR is merged, agree the next issue with the user (see the Roadmap). Otherwise continue with the first unchecked item of **Issue #16 scope** below. Do not work outside that list without asking the user. Tick the item, and update this file, in the same commit that completes it.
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
| Simple Constraint Validator (#16). See the details below the table. | `src/e2eps/validation/`, `KpiReport.validation`, CLI `validate`, public `geometry_up`, `hop_min_elevation_rad`, `scan_reachable` in `network/state.py` | `tests/validation/`, `tests/pipeline/test_pipeline_run.py`, `tests/test_cli.py` | ADR-E2EPS-033 |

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
- `run_simulation` validates first (`validate_plan`) and raises `PlanRejectedError` on tier 0 or 1 violations; the report is in `kpis.validation`.
- `schedule_plan` no longer takes `regenerative_nodes`; regeneration comes from the scenario.
- Golden snapshot: `tests/pipeline/golden/kpi_report.json`; regenerate with `E2EPS_UPDATE_GOLDEN=1 pytest tests/pipeline/test_pipeline_golden.py` and review the diff.
- CLI: `python -m e2eps run --plan P --scenario S --time-base T [--out report.json] [--percentiles ...] [-v]`.

**Validator details**
- `violations.py`: `Tier`, `Rule`, frozen pydantic `Violation` and `ValidationReport` (`valid`, `violations` sorted by tier, `counts` per rule, `rejections()`), `failing_steps`, `PlanRejectedError`, `require_valid`.
- `references.py`: `reference_violations` (unknown carrier or node, not a user terminal, unsupported hop), `terminal_overlap_violations` with `shared_steps`.
- `geometry.py`: `primary_links` (distinct rank-0 links per entry), `link_geometry_violations` (line of sight, minimum elevation, scan limit per phased-array RF end), `geometry_violations` over the entries with the run's provider.
- `power.py`: `over_budget`, `rf_antenna(node, *, port)`, `power_violations` over `rf_power_w`.
- `validate.py`: `validate_plan` runs tier 0, and tiers 1 and 2 only when tier 0 passes.
- CLI exit codes: 0 valid or run done, 1 plan rejected, 2 invalid or unreadable inputs.
- Golden scenario made valid (ADR-E2EPS-033): ut2 on c1 for 0–150 s then c2 for 150–300 s; c1 entry 1 ends at 260 s; ut1's entry-0 primary is ogs1→sat1→ut1, with ogs1's optical range at 1400 km, so the RF backup serves at steps 0–3; sat1 user power is the only tier 2 flag.

## Issue #14 (done)

All seven items (evaluator, scenario catalogue, position provider, Network State Builder, plan interference deltas, KPIs, end-to-end pipeline) were merged in #15. See the Done table and ADR-E2EPS-023 to 031.

## Issue #16 scope (binding checklist, in order)

Simplest Constraint Validator following ADR-E2EPS-014: references, geometry and power budgets only. No spectrum, capability, PFD, EIRP-density or thermal rules. The source of truth is issue #16; this list mirrors it.

Decisions confirmed by the user (record in ADR-E2EPS-033):
- tier 0 and tier 1 reject the plan; tier 2 only flags (ADR-E2EPS-014);
- tier 1 checks primary paths only, because backups exist to cover a failed primary;
- one violation per element and rule, with the first step, step count, worst measured value and limit, rather than one per step;
- the phased-array scan limit **is** a tier 1 rule: off-axis angle at or below `max_scan_deg` at each phased-array end of an RF hop (user choice).

- [x] 1. **Violation model.** Module `src/e2eps/validation/` with:
  - `violations.py`: `Tier` (0, 1, 2), a frozen pydantic `Violation` (tier, rule, element, entry index, first step, step count, measured, limit, message);
  - a pydantic `ValidationReport`: `valid` (no tier 0 or 1 violation), violations, counts per rule.
- [x] 2. **Tier 0, references** (`validation/references.py`). Move `reference_errors` from `pipeline/run.py`: unknown carriers and path nodes, terminals that are not user terminals. Add a user terminal on more than one carrier at the same step (ADR-E2EPS-022), from the schedules.
- [x] 3. **Tier 1, geometry** (`validation/geometry.py`):
  - pure helpers reusing the Network State Builder's checks: line of sight, elevation of the ground end at or above `min_elevation_deg`, and phased-array off-axis angle at or below `max_scan_deg` at either RF end;
  - an adapter over primary paths at their scheduled steps, using the run's `PositionProvider`.
- [x] 4. **Tier 2, power budgets** (`validation/power.py`):
  - a pure helper over a (steps,) power series and a budget, giving steps over budget and the peak;
  - an adapter over `rf_power_w` and each antenna's `power_budget_w`.
- [x] 5. **Entry points:**
  - `validate_plan(plan, scenario, time_base, *, position_provider=None) -> ValidationReport` runs tier 0, then tiers 1 and 2 only if tier 0 passes;
  - `run_simulation` validates first and raises `PlanRejectedError(ValueError)` carrying the report, replacing `check_references`;
  - `SimulationResult.validation` holds the report, and `KpiReport.validation` (optional) puts it in the JSON;
  - CLI: `python -m e2eps validate --plan --scenario --time-base [--out]`, exit 0 when valid, 1 when rejected;
  - `run` prints the rejection reasons.
- [x] 6. **Tests and docs:**
  - unit tests per module, including private functions;
  - golden scenario: make the plan valid and regenerate the snapshot:
    - start the return carrier c2 after ut2 sees sat2 above minimum elevation;
    - keep ut1's primary within sat1's scan limit, so a backup is used only when a primary fails on the link budget, or drop the backup assertion;
    - sat1's power overload stays as a tier 2 flag;
  - rejected-plan tests with the old c2 timing and the old scan geometry;
  - ADR-E2EPS-033, TDD (API paragraph, assumption), README CLI, handoff file and issue;
  - commit, then open the PR when none is open.

## Roadmap after #14

1. **Computed co-frequency interference** (deferred from #14 item 5): co-frequency carriers at the same receiver add to I, with antenna discrimination; fills the computed term of ADR-E2EPS-028.
2. **Constraint Validator, simple version:** issue #16 (done, PR pending merge). Spectrum and capability rules come later.
3. **Run Manager**, with the step cache and parallel steps.
4. **Results & Metrics Publisher** (#8).
5. **Scenario Generator** (#9).
6. **React demo frontend** (#10).

## Open questions

- Orbit Model: answered, in-process for the demo (ADR-E2EPS-032).
- API endpoint so the frontend can run the E2EPS and the validator: next candidate after #16 (user).
- Scenario model fields and the realistic range table for generated values (#9).

## Conventions to remember

- Pure numpy functions with keyword-only parameters. Pydantic only at the adaptor edge. Private functions are tested.
- Hop axis last; linear powers. An unavailable hop has SINR 0. Reason codes come from `e2eps_perf.diagnostics.ReasonCode`.
- One open PR at a time; commit each self-contained change with the Copilot trailer.
