# E2EPS Implementation Status (handoff)

Single source for picking up implementation work from a new session. It is updated in the same commit as every implementation change (see `.github/copilot-instructions.md`, Git workflow). Design detail lives in the ADRs and the [TDD](e2eps-tdd.md); this file records only where the implementation stands and what comes next.

| Field | Value |
|---|---|
| Last updated | 2026-12-18 |
| Active issue | #30 Copilot session report and submission package |
| Active branch | `30-submission` |
| Open PR | Session report and submission package (closes #30), branch `30-submission`; after merge, run `make submission-zip` on `main` |
| Previous | #29 merged (#24 PR 4, closes #24): presentations, local deployment scripts, delivery package, Service Demand & SLA module, Azure and AWS reference; #28 merged (#24 PR 3): development setup, AI workflow, prompt log and `make submission-zip`; #27 merged (#24 PR 1): C4 refresh, SysML, target interfaces and ICD; #26 merged (closes #25): scenario assistant with live progress and the Caribbean cruise example; #23 merged (#18 PR 5, closes #18): Study builder tab and branding; #8, #9 and #10 closed as not planned (no implementation); #22 merged (#18 PR 4): single path per terminal, carrier highlight, mounted tabs, KPI and asset multi-select; #21 merged (#18 PR 3): KPI dashboards tab and optical link capacity sharing; #20 merged (#18 PR 2): frontend scaffold, Scenario and plan tab and 3D constellation view; #19 merged (#18 PR 1): delta-only interference default and the demo API; #17 merged (closes #16): simple Constraint Validator; #15 merged (closes #14): core pipeline and CLI |
| Validation | `make e2eps-check` and `make frontend-check` in CI; locally with the untracked repo-local `.venv` (`make e2eps-install`) and `frontend/node_modules` (`make frontend-install`) |

## Resume here

1. Read this file, then ADR-E2EPS-020 (demo frontend), 031 (pipeline), 032 (in-process positions), 033 (validator), 034 (delta-only interference), 035 (demo API), 036 (demo frontend), 037 (3D constellation plan view), 038 (KPI dashboards and shared session), 039 (optical link capacity sharing) 040 (single path per terminal), 041 (Study builder tab), 042 (scenario generator assistant), 043 (Digital Twin architecture refresh), 044 (SysML views), 045 (target interfaces and technologies), 046 (development workflow record and submission package), 047 (challenge presentation), 048 (local deployment scripts), 049 (simplified delivery package) 050 (Service Demand & SLA module) 051 (Azure and AWS reference mapping) and 052 (submission package layout and session report).
2. Run `git fetch` and `gh pr list --state open`, then check out the active branch (or, once its PR is merged, a new branch from `main` for the next PR).
3. #24 is complete once PR 4 on `24-presentation` is merged. Then ask the user for the next issue (candidates: the open Codex findings, the Run Manager, computed interference). Until then, do not work outside **Issue #24 scope** below.
4. Validate locally with the repo-local `.venv` (create it once with `make e2eps-install`):

   ```sh
   .venv/bin/ruff format src tests libs
   .venv/bin/ruff check src tests libs
   .venv/bin/mypy --config-file=mypy.ini src tests libs/e2eps-perf/src libs/e2eps-perf/tests
   .venv/bin/pytest -q -n 4 tests libs/e2eps-perf/tests --cov=e2eps --cov=e2eps_perf
   ```

   Frontend: `make frontend-install` once, then `make frontend-check` (lint, `tsc`, Vitest with coverage, build). For a live check run `make e2eps-api` and `make frontend-dev` in two terminals (use `API_PORT=8010` and `VITE_E2EPS_API_URL=http://127.0.0.1:8010` when port 8000 is taken).

   To debug the API, use the VS Code launch config "Debug: E2EPS API (FastAPI, port 8020)" in `/home/sesadm/arc/.vscode/launch.json` (outside the repo), with `./scripts/frontend-dev.sh` (frontend on 5180, API on 8020; it installs the assistant SDK into `.venv` when missing).

   CI runs `make e2eps-check` and `make frontend-check`.

   Scenario assistant (ADR-E2EPS-042): `make e2eps-install-assistant` adds the optional Copilot SDK; the API needs a signed-in Copilot user. Tests never need the SDK (fake agent and fake SDK).

**Tooling notes**
- `gh` must be logged in as `panurjoma`.
- Push with `git -c "credential.helper=!gh auth git-credential" push`.
- `gh pr view` and `gh pr edit` fail with a Projects-classic GraphQL error, so use `gh api repos/panurjoma/E2EConstellationPerformanceSimulator/pulls/N` instead.
- Environments stay inside the repo and untracked: Python in `.venv/` (`make e2eps-install`, which overrides any active `VIRTUAL_ENV`), npm packages in `frontend/node_modules/`. Never install into the shared `/home/sesadm/arc/.venv`; its `httpx` is too new for the Starlette test client.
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
| Plan interference deltas (#14 item 5). See the details below the table. | `src/e2eps/interference/`, `plan/models.py`, `network/state.py` | `tests/interference/`, `tests/plan/`, `tests/network/` | ADR-E2EPS-028, 034 |
| Demo API (#18 PR 1): delta-only interference default, `ecef_to_geodetic`, `run_series`, FastAPI `/health`, `/validate`, `/plan-view`, `/run` | `src/e2eps/api/`, `pipeline/series.py`, `geometry/wgs84.py` | `tests/api/`, `tests/pipeline/test_pipeline_series.py`, `tests/geometry/` | ADR-E2EPS-034, 035 |
| Demo frontend scaffold and tab 1, Scenario and plan (#18 PR 2): typed API client, study loading with the bundled example, validation lines, Plotly globe or flat map fitted to the nodes, carrier highlight and details, step playback | `frontend/src/` (`api/`, `study/`, `planView/`, `validation/`, `components/`), `frontend/public/examples/`, make `frontend-*` targets, CI `frontend` job | tests next to each module in `frontend/src/` (Vitest, 100% statements) | ADR-E2EPS-036 |
| Constellation plan view (#18 PR 2, item 8b): `/plan-view` orbit rings and hop descriptors, globe.gl 3D globe with RF beams and optical lasers, satellites filter, Links and Constellation tabs, 24-satellite example | `src/e2eps/api/plan_view.py`, `frontend/src/components/Globe3D.tsx`, `frontend/src/planView/{geo,hops,scene3d,links}.ts`, `frontend/src/study/constellation.ts`, `frontend/public/examples/constellation/` | `tests/api/test_api_plan_view.py`, `tests/test_examples.py`, tests next to each frontend module | ADR-E2EPS-037 |
| End-to-end pipeline and CLI (#14 item 7). See the details below the table. | `src/e2eps/pipeline/`, `src/e2eps/cli.py`, `src/e2eps/__main__.py`, `ReasonCode.NOT_SCHEDULED` | `tests/pipeline/` (golden scenario in `tests/pipeline/golden/`), `tests/test_cli.py` | ADR-E2EPS-031 |
| Study builder tab (#18 PR 5): reference deep copy, debounced validation, carriers, entries and routes, assets, Walker generator, raw JSON, Apply and Download | `frontend/src/builder/`, `frontend/src/components/builder/` | tests next to each module | ADR-E2EPS-041 |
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
- Plan schema: `NodePath.interference` holds one `NodeInterference(rx_db, tx_db)` per node (both optional, >= 0). The first node has no rx side and the last no tx side. Optional per path; a path without it adds no plan interference (ADR-E2EPS-034).
- `NodePath.link_deltas_db` and `plan_deltas_db(path)`: hop i takes node i's tx and node i+1's rx; NaN when absent (`PathTopology.tx_delta_db`, `rx_delta_db`).
- `interference/delta.py`: `delta_degradation`, `plan_delta_interference_w` (`I = N (10^(Δ/10) - 1)` per side, summed) and `combine_interference` (flags per mode).
- `network/state.py`: `check_optical_deltas` rejects deltas on optical hops; `build_path_inputs(..., interference_mode=DELTA_ONLY, interference_w=0)` adds fixed C/I always, plus the computed term and/or plan deltas per mode; `build_entry_inputs` passes the entry's mode.
- Computed co-frequency interference is a future improvement (user choice): plans accept only `delta_only`, the default, and reject the computed modes (ADR-E2EPS-034).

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

## Issue #16 (done)

Simple Constraint Validator merged in #17 (ADR-E2EPS-033). See the Done table and the validator details.

## Issue #25 scope (done, closed by #26)

A text box in the Study builder sends requests to a Copilot agent behind the API, which proposes studies in the API format. Decisions confirmed by the user (2026-12-17): proposals show a **Load into builder** button; model `claude-sonnet-5.5`; the SDK in an optional Poetry group; read-only tools plus `validate_study`.
- [x] 1. pydantic 2.5.3 → 2.11.10 (SDK requirement) and the optional `assistant` group with `github-copilot-sdk` 1.0.35; `make e2eps-install-assistant`.
- [x] 2. `src/e2eps/assistant/`: prompt and proposal extraction, study check and `validate_study`, agent port and `answer`, Copilot adapter (persistent session `e2eps-scenario-assistant` in the repo, resumed across restarts; parent CLI variables removed so the bundled runtime is used).
- [x] 3. `POST /assistant` and `POST /assistant/reset` (503 when unavailable; agent closed on shutdown).
- [x] 4. Frontend assistant panel in the Study builder (conversation, busy state, proposal summary, Load into builder, New conversation).
- [x] 5. Live check: a request on the 24-satellite example produced a valid proposal loaded into the draft (about 2 minutes, since the whole study is re-emitted); reset works.
- [x] 6. ADR-042, TDD, README and this file. PR #26 opened (closes #25).
- [x] 7. Live progress (user request after the first live use): `POST /assistant/stream` (NDJSON progress, then the reply or an error), `progress.py` and `stream.py`; the panel shows the steps and streamed text live, and keeps the steps with each turn. Checked live with a throwaway session (tool step after about 4 s, then streamed text and the reply).
- [x] 8. `scripts/frontend-dev.sh` installs the assistant SDK when `.venv` lacks it.
- [x] 9. Caribbean cruise example (`frontend/public/examples/caribbean/`): the study built with the assistant (carrier c5 from the Miami gateway via sat51 to the moving `ut_msc_caribean`), bundled as a third load option and checked in `tests/test_examples.py`.

## Issue #24 scope (binding checklist, in order)

Align the architecture documentation with the implementation, add SysML views, document the development setup and AI workflow, and produce the challenge presentation and submission package. No new simulation features. The source of truth is issue #24; this list mirrors it.

Decisions confirmed by the user (2026-12-17):
- keep the target views and add "as implemented" views, with elements tagged as implemented or target;
- SysML as PlantUML diagrams in the SysML style (block definition, internal block and activity), rendered through a pinned Docker image by a `make` target;
- the presentation is a self-contained HTML deck built with `/home/sesadm/arc/ses-design-presentation` (a manual pack, following its AGENTS.md; unbranded at the user's request). Nothing is committed or pushed in that repo without asking; the exported HTML is copied to `docs/presentation/`;
- extras: the development setup and AI workflow with the prompts used, a `make` target for the submission ZIP with git history, and the questions for the Engineering teams.

**PR 1: C4 refresh**
- [x] 1. Tags `#Implemented` and `#Target` in the specification, applied to every element.
- [x] 2. E2EPS as-implemented components (C3): plan and scheduling, scenario adaptor, position provider, network state builder and link budget, interference deltas, evaluator, optical sharing, KPI aggregation, constraint validator, pipeline, CLI, API and the `e2eps-perf` library.
- [x] 3. The as-implemented run workflow (dynamic view) with the data exchanged at each step, and the demo use cases (build, validate, plan view, run).
- [x] 4. The Digital Twin solution architecture showing implemented and target parts; local deployment as two processes plus CI; a development setup view.
- [x] 5. `make c4-validate` and `make c4-build`; refresh the PNGs in `docs/diagrams/assets/`; ADR-043, TDD, arc42, README and handoff. Open PR 1.

**PR 2: SysML views (PlantUML)** (merged into PR 1, together with ADR-045 and the [ICD register](../ICD/README.md))
- [x] 6. A block definition diagram of the E2EPS blocks and libraries, an internal block diagram with ports and data items, and an activity diagram of one run.
- [x] 7. A `make sysml-build` target (pinned PlantUML image) writing to `docs/diagrams/sysml/`; the docs CI job; ADR-044, TDD, README and handoff. Open PR 2.

Done in PR 1 (2026-12-17): C4 model with 6 subsystems, the Study Contract, 7 externals and status tags (ADR-043); SysML BDD, IBD, run activity and requirements with `make sysml-build` and the docs CI job (ADR-044); target interfaces and technologies (Redis Streams and job queue, step blocks, Parquet ephemeris cache and emulation profiles, PostgreSQL, TimescaleDB, async runs with NDJSON/SSE, JSON Schema contract, external formats, OpenTelemetry, OIDC roles and team quotas, assistant sessions, run provenance) (ADR-045); Study API ICD with the generated OpenAPI (`make e2eps-openapi`) and the interface register; TDD 0.4, arc42, READMEs. The P1 to P3 priority list in ADR-043 was reconstructed and needs the user's confirmation.

**PR 3: Development setup, AI workflow and submission package**
- [x] 8. A development setup and AI workflow document: tooling, Copilot CLI instructions and agents, the handoff loop, the ADR discipline and token minimisation; a curated prompt log.
- [x] 9. A `make submission-zip` target: a clean clone with git history, without untracked environments or build outputs; README and handoff. Open PR 3.

Done in PR 3 (2026-12-17): [`docs/development/README.md`](../../development/README.md) (setup, context sources, agents, MCP servers, working loop, token saving, lessons) and the [prompt log](../../development/prompt-log.md) (63 curated prompts in 9 phases); `make submission-zip` writes `dist/submission/E2EConstellationPerformanceSimulator-<sha>.zip` from a clean clone with `.git` (ADR-046).

**Open Codex review findings (triage).** These threads on merged PRs were never answered. Each needs a check against `main`: fix it in its own issue, or reply and resolve it. Spot checks confirmed the two marked *open*. The backup-path ones may be obsolete since ADR-040 (single path per terminal).

| PR | File | Finding |
|---|---|---|
| #11 | `libs/e2eps-perf/src/e2eps_perf/sinr.py` | Preserve NaN noise and interference in hop SINR |
| #13 | `src/e2eps/evaluator/path.py` | Sum queueing delays across regenerative segments |
| #15 | `src/e2eps/kpi/stats.py` | Preserve infinite delays when computing percentiles (*open*) |
| #15 | `src/e2eps/kpi/service.py` | Distinguish backup ranks from flattened serving-path indices (ADR-040?) |
| #15 | `src/e2eps/kpi/service.py` | Count path switches using identities stable across plan entries (ADR-040?) |
| #20 | `frontend/src/components/PlanViewTab.tsx` | Discard API results after the loaded study changes |
| #20 | `frontend/src/components/PlanViewTab.tsx` | Merge file reads into the latest study parts |
| #21 | `frontend/src/components/KpiTab.tsx` | Discard run responses after the study has been replaced |
| #21 | `frontend/src/kpi/traces.ts` | Resolve serving-path indices before labeling backup routes (ADR-040?) |
| #23 | `frontend/src/components/builder/ConstellationSection.tsx` | Give generated satellites a usable default interface |
| #26 | `src/e2eps/assistant/study_check.py` | Validate the complete proposal against the API request schema |
| #26 | `src/e2eps/assistant/copilot_agent.py` | Stop the newly started client when authentication lookup fails (*open*) |

**PR 4: Presentation**
- [x] 10. A manual pack in ses-design-presentation:
  - problem and scope;
  - the Digital Twin solution architecture;
  - the E2EPS architecture and workflow;
  - the implemented modules and the defence of their inputs and outputs;
  - the demo;
  - assumptions, limitations and questions for the Engineering teams;
  - the development setup and AI workflow;
  - future improvements.
- [x] 11. Run validate, build, export and `test:browser` there, and copy the single HTML file to `docs/presentation/`; README and handoff. Open PR 4, which closes #24.
- [x] 12. Added on PR 4 at the user's request: one-command local deployment `scripts/local-deploy.sh` (Linux, `make local-deploy`), `scripts/local-deploy.ps1` and `scripts/local-deploy.cmd` (Windows), which install `.venv`, `.tools/poetry` when Poetry is missing, and `frontend/node_modules`, then run both processes. CI job `local-deploy` smoke-tests them on Ubuntu and Windows (ADR-E2EPS-048). README fully refreshed (local deployment, scope, repo map, future improvements).
- [x] 13. Added on PR 4: the presentation is unbranded (no logo, a neutral navy and teal palette, system fonts; ADR-E2EPS-047 updated). Local deployment scene and AI workflow card updated to 48 ADRs.
- [x] 14. Added on PR 4: simplified delivery package `docs/delivery/` for the 30-minute talk (ADR-E2EPS-049). Separate LikeC4 workspace with six views (dev setup, DT context, E2EPS modules, two workflow sequences, cloud scaling with paths 1 to 4), built green/solid against proposed grey/dashed; `make delivery-c4-{preview,validate,build,export}` and a docs CI job; unbranded 13-slide deck `docs/delivery/presentation/e2eps-delivery-2026.html` (pack `e2eps-delivery-2026` in ses-design-presentation, uncommitted there); README with the run sheet. Merged with PR #29.
- [x] 15. Added on PR 4: Service Demand & SLA module (target) in Planning, upstream of the Mission Planner: customer SLA targets, terminals and area to serve as versioned demand sets (ADR-E2EPS-050). Added to the delivery views (`dt_context`, `workflow_production`, `cloud_scaling`), the full C4 model and Mode B view, the TDD, the ICD register and the delivery deck.
- [x] 16. Added on PR 4: delivery view `cloud_providers`, the cloud deployment of `cloud_scaling` with the Azure and AWS option in each node title (ADR-E2EPS-051); new deck slide 11 (14 slides).

## Issue #30 scope (session report and submission)

- [x] 1. `docs/development/session-report.md`: prompts, calls, tokens and AI credits by model, agent and day from the local session store; prompt log section 10 (prompts 64 to 72) (ADR-E2EPS-052).
- [x] 2. `make submission-zip` layout: root `SUBMISSION.md` (GitHub link, contents, run), `delivery/`, `session/` and the clean clone with `.git`; no environments.
- [ ] 3. Merge the PR, then run `make submission-zip` on `main` (ZIP stays untracked in `dist/submission/`).

## Issue #18 scope (done, closed by #23)

Local demo: a FastAPI backend and a React frontend, each in its own process; no Docker or Kubernetes yet. Scenario, plan and time base are selected from JSON files (no generator yet, #9). The source of truth is issue #18; this list mirrors it.

Decisions confirmed by the user (record in the ADRs named below):
- interference: `delta_only` is the default; a path without deltas adds no plan interference (0 dB, fixed C/I still applies); `computed` and `computed_plus_delta` are rejected as not supported yet (ADR-E2EPS-034, amends 028);
- backend: FastAPI, with the existing pydantic models as request and response bodies (ADR-E2EPS-035);
- positions for the plan view come from a backend endpoint (in-process Keplerian provider), not from the frontend;
- `/run` returns the `KpiReport` plus per-step series per carrier and terminal;
- frontend: React, Vite and TypeScript in `frontend/` (npm), Plotly for the globe and the charts (ADR-E2EPS-036);
- ports: API on 8000, frontend on 5180 (LikeC4 uses 5173);
- delivery: four sequential PRs (live editing added as PR 4);
- KPI tab (PR 3): it shares the study, plan view, run and step with tab 1 (state held by the App); the time-series charts show a marker at the shared step; asset utilisation as bars per resource (unused interfaces hidden, sorted by peak, an interface selector for its series against capacity) and as a heatmap of interfaces over steps (ADR-E2EPS-038).

**PR 1: interference default and backend API**
- [x] 1. **Interference default** (ADR-E2EPS-034): default `delta_only`, missing deltas mean 0 dB, reject the computed modes in the plan schema; update the plan, network and interference tests; the golden snapshot must not change.
- [x] 2. **Geodetic conversion:** pure `ecef_to_geodetic` in `geometry/wgs84.py`, with round-trip tests.
- [x] 3. **Series:** pure `run_series(result)` giving JSON-ready per-step arrays per carrier and terminal (offsets, entry index, scheduled, throughput, goodput, demand, SINR, margin, MODCOD, delay, serving path, reason).
- [x] 4. **API** (`src/e2eps/api/`, ADR-E2EPS-035):
  - `create_app(*, cors_origins)`;
  - `StudyRequest {scenario, plan, time_base}`;
  - `GET /health`;
  - `POST /validate` returns a `ValidationReport`;
  - `POST /plan-view` returns node tracks (latitude, longitude and altitude per step) and the scheduled paths of each entry (renamed from `/positions`);
  - `POST /run` returns `{kpis, series}`, and 422 with the `ValidationReport` for a rejected plan;
  - bodies are strict JSON (NaN and infinities as `null`); other `ValueError`s answer 400.
- [x] 5. **Tooling:** added `fastapi` 0.109.2 and `uvicorn` 0.27.1 (`httpx` 0.26.0 for tests) with `poetry lock`; `make e2eps-install` and `make e2eps-api` (uvicorn on port 8000); API tests with the FastAPI test client on the golden scenario; ADR-034 and 035, TDD, README and handoff. Open PR 1.

**PR 2: frontend scaffold and tab 1 (scenario and plan view)**
- [x] 6. **Scaffold** `frontend/` (Vite, React, TypeScript, ESLint, Vitest), with a typed API client and the backend URL in config. Make targets for install, dev (port 5180), lint, test and build, and a CI job for the frontend (ADR-E2EPS-036).
- [x] 7. **Tab 1:**
  - file pickers for the scenario, plan and time base;
  - a Validate button showing the reject and flag lines;
  - a Plotly globe with satellites, gateways and terminals, and the active carrier paths per step;
  - a step time control (play, pause, step, speed) and a carrier selector with its configuration.
- [x] 8. Component tests, docs (TDD, README run instructions for both processes, handoff); open PR 2.
- [x] 8b. **Constellation view upgrade** (added on PR 2 by the user, ADR-E2EPS-037):
  - [x] backend `/plan-view`: an orbit ring per satellite and hop descriptors per path;
  - [x] a 24-satellite constellation example, with the golden study kept as "basic";
  - [x] a globe.gl 3D globe with satellite icons, orbit rings, RF spread beams and single-line optical lasers (ISLs are optical only), and backups dashed;
  - [x] a flat-map option (Plotly), a Satellites filter (all or in use) and a Show orbits toggle;
  - [x] panel tabs: Carrier, Links (per hop, with technology and interfaces) and Constellation (satellites by orbital plane);
  - [x] ADR-037, TDD, README and handoff.

**PR 3: tab 2 (KPI dashboards)**
- [x] 9a. **Shared state:** the App holds the study, validation report, plan view, run result and playback step; both tabs read them, so switching tabs keeps them (`study/session.ts` reducer, `study/useStudySession.ts` hook, `components/callApi.ts`).
- [x] 9. **Tab 2** (`components/KpiTab.tsx`; pure modules in `src/kpi/`: `format`, `cards`, `scope`, `traces`, `modcod`, `assets`):
  - run through `/run` (`ApiClient.run`), showing the report of a rejected plan;
  - a scope selector (run, carrier, terminal) for the cards and charts;
  - KPI cards for the run, carriers and terminals;
  - time series of throughput against demand, SINR and margin, delay, serving path and reason;
  - MODCOD distribution;
  - asset utilisation (power, bandwidth, throughput) per interface, as bars and a heatmap, with an interface selector showing its use against capacity;
  - validation flags;
  - a marker at the shared step on the time-series charts, with the step control.
  - checked live on both examples (constellation and basic).
- [x] 10. Component tests, docs (ADR-E2EPS-038, TDD, README), handoff; open PR 3.
- [x] 10b. **Optical link capacity sharing** (ADR-E2EPS-039, requested on PR 3): `e2eps_perf.transport` cut, `pipeline/optical.py` applied after carrier contention, per-link optical asset usage, validator rules `optical_terminal_count` (tier 1) and `optical_capacity` (tier 2, renamed "budget"); golden KPI snapshot regenerated (assets only).

**PR 4: fixes** (requested by the user on 2026-12-17, ADR-E2EPS-040; replaces the former live-editing PR)
- [x] 11a. **Single path per terminal:** `TerminalRoute.path` is one `NodePath` and a terminal is in at most one beam per entry; backups, `serving_path`, `backup_fraction`, `path_switches` and path rank removed from the backend, API and frontend; examples and golden files rewritten (the `e2eps_perf` library is unchanged).
- [x] 11b. **Selected carrier** drawn in red, the others hidden, on the globe and flat map.
- [x] 11c. **Tabs stay mounted**, so tab 1 keeps its view state.
- [x] 11d. **KPI multi-select:** several carriers or terminals overlaid (`kpi/palette.ts`, `scopeRateTraces`, `modcodComparisonTraces`) with a comparison table (`KpiComparison`); several asset interfaces overlaid (`components/MultiSelect.tsx`).
- [x] 11e. **Bandwidth:** `available_bandwidth_hz` in the constellation example; used MHz plotted where no capacity is declared.
- [x] 11f. ADR-040, TDD, README, handoff; open PR 4.

**PR 5: Study builder tab** (leftmost tab; replaces live editing in tab 1, which stays a viewer)
- [x] 12. Start from a reference study (an example or the loaded files) and edit a RAM deep copy; **Apply** sends it to the shared session, **Download** saves the JSON files; reset to the reference.
- [x] 13. A debounced `/validate` after each edit, with the violations shown in the builder.
- [x] 14. Carriers (add or remove, bandwidth, frequency, roll-off, MODCOD table), plan entries (interval, terminals, share, demand) and the time base.
- [x] 15. Rerouting: an ordered node list per terminal with dropdowns filtered by valid node kinds (ends: gateways and terminals; inside: satellites and gateways), add or remove nodes, and a transmit power per hop.
- [x] 16. Assets: RF antennas (power, bandwidth, gain, frequency limits) and optical terminals (data rate, count, power); add or remove gateways and terminals.
- [x] 17. Constellation: a Walker generator (planes, satellites per plane, altitude, inclination, phasing, template payload) and per-satellite edits.
- [x] 17b. **Branding** (requested by the user on PR 5): a satellite favicon (`frontend/public/favicon.svg`), a satellite logo in the header and a satellite icon on every tab.
- [x] 18. Component tests, docs (ADR, TDD, README), handoff; open PR 5 and close #18 (update the issue text, which still says Plotly for the globe).

## Roadmap

1. **Frontend–backend demo:** issue #18, closed by #23 (API, plan view tab, KPI dashboard tab, fixes and the Study builder tab).
2. **Scenario generator assistant:** issue #25, closed by #26.
3. **Architecture refresh, development setup and challenge presentation:** issue #24, closed by #29 (`docs/presentation/`, ADR-E2EPS-047).

## Future improvements

- **Run Manager**, with the step cache and parallel steps (moved out of the implementation plan by the user).
- **Computed co-frequency interference** (deferred from #14 item 5): co-frequency carriers at the same receiver add to I, with antenna discrimination; fills the computed term of ADR-E2EPS-028. Until then only the plan deltas are accepted (`delta_only`, ADR-E2EPS-034).
- **Full Constraint Validator:** spectrum, capability, EIRP and PFD rules (ADR-E2EPS-014).
- **Results & Metrics Publisher**, **AI-assisted Scenario Generator** and the **rest of the demo frontend** (closed without implementation as #8, #9 and #10). The scenario assistant (#25, ADR-E2EPS-042) covers part of the generator interactively.
- **Frequency switch on RF hops:** a carrier has one `center_frequency_hz` today, used on every RF hop. Support a different uplink and downlink frequency per hop (frequency translation at the satellite, for example Ka 30 GHz up and 20 GHz down), so the link budget, the spectrum checks and the interference deltas use each hop's own frequency.
- **Scenario assistant:** JSON patch proposals instead of the whole study (faster and cheaper on large studies); a stop button that aborts the running turn.
- **Deployment:** Docker Compose or Kubernetes for the API and frontend; Orbit Model as a gRPC service (ADR-E2EPS-032).

## Open questions

- Orbit Model: answered, in-process for the demo (ADR-E2EPS-032).
- KPI tab: an availability-over-time curve is not plotted yet (only reason timelines and cards).
- Scenario model fields and the realistic range table for generated values (#9).
- PR 5: whether the KPI tab also needs an availability-over-time curve (raised, not confirmed).

## Conventions to remember

- Pure numpy functions with keyword-only parameters. Pydantic only at the adaptor edge. Private functions are tested.
- Hop axis last; linear powers. An unavailable hop has SINR 0. Reason codes come from `e2eps_perf.diagnostics.ReasonCode`.
- One open PR at a time; commit each self-contained change with the Copilot trailer.
