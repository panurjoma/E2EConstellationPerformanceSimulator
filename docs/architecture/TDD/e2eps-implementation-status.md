# E2EPS Implementation Status (handoff)

Single source for picking up implementation work from a new session. It is updated in the same commit as every implementation change (see `.github/copilot-instructions.md`, Git workflow). Design detail lives in the ADRs and the [TDD](e2eps-tdd.md); this file records only where the implementation stands and what comes next.

| Field | Value |
|---|---|
| Last updated | 2026-12-14 |
| Active branch | `7-implement-e2eps-perf-library` |
| Open PR | #11, which closes #7 and carries #12 through the merged PR #13 |
| Validation | `make e2eps-check` in CI; locally `PYTHONPATH=src:libs/e2eps-perf/src` with the shared venv (`ruff`, `mypy`, `pytest`) |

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
| Plan schema v1 (pydantic, structural checks) and `schedule_plan` (entries to step indices, flattened path priority, regeneration mask, delta per hop) | `src/e2eps/plan/` | `tests/plan/` | ADR-E2EPS-021 |

## Next (in order)

1. **Network State Builder plus a simple link budget.** Fill `PathInputs` per scheduled path and step: EIRP, G/T, FSPL, impairments, distance, `hop_up`, noise. Decide how the per-terminal access hop reduces to one carrier value (open item in ADR-E2EPS-021).
2. **Interference Evaluator.** Computed interference combined with the plan delta (`computed`, `computed_plus_delta`, `delta_only`).
3. **Power coupling.** Shared asset power across the signals through one asset.
4. **KPI aggregation.** Availability, throughput, delay and capacity over time and region.
5. **Step cache.** Do not recompute a carrier and asset step.
6. **Outer components:**
   - Constraint Validator, including catalogue reference checks for the plan;
   - Run Manager;
   - Orbit Model or position provider;
   - Results Publisher (#8);
   - Scenario Generator (#9);
   - React frontend (#10).

## Open questions

- Orbit Model: gRPC service or in-process (unanswered).
- Scenario model fields and the realistic range table for generated values (#9).

## Conventions to remember

- Pure numpy functions with keyword-only parameters. Pydantic only at the adaptor edge. Private functions are tested.
- Hop axis last; linear powers. An unavailable hop has SINR 0. Reason codes come from `e2eps_perf.diagnostics.ReasonCode`.
- One open PR at a time; commit each self-contained change with the Copilot trailer.
