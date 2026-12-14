# E2EPS Implementation Status (handoff)

Single source for picking up implementation work from a new session. It is updated in the same commit as every implementation change (see `.github/copilot-instructions.md`, Git workflow). Design detail lives in the ADRs and the [TDD](e2eps-tdd.md); this file records only where the implementation stands and what comes next.

| Field | Value |
|---|---|
| Last updated | 2026-12-14 |
| Active branch | `7-implement-e2eps-perf-library` |
| Open PR | #11 (CI green at `01c0c10`). It closes #7 and carries #12 through the merged PR #13; #12 closes when #11 merges into `main`. |
| Last commit | `01c0c10`, ADR-E2EPS-022: endpoint kinds, signal-flow paths, per-hop power |
| Validation | `make e2eps-check` in CI; locally `PYTHONPATH=src:libs/e2eps-perf/src` with the shared venv (`ruff`, `mypy`, `pytest`) |

## Resume here

1. Read this file, then ADR-E2EPS-021 and 022 (plan schema), 017 (transparent and regenerative) and 016 (pipeline and coupling).
2. Run `git fetch` and `gh pr list --state open`.
   - If #11 is still open, keep working on `7-implement-e2eps-perf-library`; do not open a new PR.
   - If #11 has merged, branch from `main` and use a new issue for the next step.
3. Start **Next 1, the Evaluator per terminal**. Write code in `src/e2eps/evaluator/` and tests in `tests/evaluator/`, then update this file in the same commit.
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
| Evaluator core: `evaluate_path` (worst segment, bottleneck capacity, delay, reason), `evaluate_carrier` (first available path serves, availability OR), `serve_terminals` (plan shares) | `src/e2eps/evaluator/` | `tests/evaluator/` | ADR-E2EPS-015, 017 |
| Plan schema (pydantic, structural checks), `schedule_plan` and `node_power_w`. See the details below the table. | `src/e2eps/plan/` | `tests/plan/` | ADR-E2EPS-021, 022 |

**Plan schema and adaptor details**
- Paths list nodes in signal-flow order, with one route per terminal (primary path, then backups) and a transmit power per hop.
- `schedule_plan` maps entries to step indices, ordering each terminal's paths as beams first, then primary and backups.
- `node_power_w` gives the per-node power sum, which couples gateways and satellites.

## Next (in order)

1. **Evaluator per terminal (ADR-E2EPS-022).** Evaluate each terminal's paths with `evaluate_path` and `evaluate_carrier`. Carrier contention then shares airtime as a time fraction: run `share_capacity_bps` on capacity 1 with demand `demand / C_terminal`, and multiply by `C_terminal`.
2. **Network State Builder plus a simple link budget.**
   - Fill `PathInputs` per scheduled path and step: EIRP from `tx_power_w` (scaled by `node_power_w` against node budgets), G/T, FSPL, impairments, distance, `hop_up` and noise.
   - Endpoint kinds and budgets come from a minimal scenario catalogue.
3. **Interference Evaluator.** Computed interference combined with the plan delta (`computed`, `computed_plus_delta`, `delta_only`).
4. **Power budget enforcement.** Per-step tier-2 check of `node_power_w` against each node's budget.
5. **KPI aggregation.** Availability, throughput, delay and capacity over time and region.
6. **Step cache.** Do not recompute a carrier and asset step.
7. **Outer components:**
   - Constraint Validator, including catalogue reference checks for the plan and the one-carrier-per-user-terminal rule;
   - Run Manager;
   - Orbit Model or position provider;
   - Results Publisher (#8);
   - Scenario Generator (#9);
   - React frontend (#10).

## Open questions

- Orbit Model: gRPC service or in-process (unanswered).
- Scenario model fields and the realistic range table for generated values (#9).
- Minimal scenario catalogue for the Network State Builder: endpoint kind, node power budget, antenna gain, G/T. Its shape needs to be agreed when Next 2 starts.
- Per-terminal evaluation (Next 1): confirm with the user that the plan share is applied as an airtime fraction when terminals have different MODCODs.

## Conventions to remember

- Pure numpy functions with keyword-only parameters. Pydantic only at the adaptor edge. Private functions are tested.
- Hop axis last; linear powers. An unavailable hop has SINR 0. Reason codes come from `e2eps_perf.diagnostics.ReasonCode`.
- One open PR at a time; commit each self-contained change with the Copilot trailer.
