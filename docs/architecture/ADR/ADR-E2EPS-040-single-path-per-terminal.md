# ADR-E2EPS-040: Single path per terminal per plan entry

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-17 |
| Author | Pablo Hinojosa |

## Context

Plan schema v1 (ADR-E2EPS-021) gave each terminal route a ranked list of paths: a primary and optional backups. The Evaluator (ADR-E2EPS-023) served each terminal on the first path that was up, so KPIs carried a serving path, a backup fraction and path switches. Overlapping beams (ADR-E2EPS-015) also let a terminal appear in more than one beam of an entry.

For the demo the user wants the plan to state exactly how each terminal is served: one path per carrier and terminal, with no failover inside the E2EPS. Backup paths also put requested power on links that carry no traffic, which made the power and bandwidth budgets harder to read, and the frontend had to draw backups dashed and label them by rank.

## Decision

- **Schema:** `TerminalRoute.path` is one `NodePath` (nodes in signal-flow order, tx power per hop, optional interference deltas). A terminal appears in at most one beam of a plan entry; the model rejects a second route (`_check_single_beam` in `src/e2eps/plan/models.py`).
- **Evaluator:** each terminal is evaluated on its plan path only. When a hop is down, the terminal is out of service with that hop's reason code; nothing switches to another path. `evaluate_carrier`, `serving_path`, `backup_fraction` and `path_switches` are removed.
- **Budgets and validation:** power, bandwidth and optical usage, and the validator tiers, count the single path, as they counted the primary path before.
- **API:** `/plan-view` terminals become `{terminal_id, path: {beam_id, nodes, hops}}` with no rank.
- **Library:** `e2eps_perf` stays generic; the restriction lives in the plan schema and the service pipeline.
- **Frontend (demo UI changes in the same PR):**
  - the selected carrier is drawn in red and the others are hidden on the globe and flat map; with no selection all carriers are drawn;
  - tabs stay mounted, so the plan view keeps its state across tab switches;
  - KPI scope and asset interfaces are multi-selects: several carriers or terminals are overlaid with a shared palette and compared in a table, and several interfaces are overlaid with their capacity lines;
  - bandwidth use is plotted in MHz where an interface has no declared capacity, and the constellation example declares `available_bandwidth_hz`.

This amends the ranked backup paths of ADR-E2EPS-021 and 023 and the overlapping beams of ADR-E2EPS-015.

## Consequences

- KPIs describe the plan as written: a hop outage on the path is a service outage. In the golden example, ut1 now has a 40 s outage (availability 0.846) and c1's reasons are `OK` 37 and `HOP_DOWN` 4.
- The KPI dashboards lose the serving-path timeline and the path switches card; the service timeline shows the reason only.
- Failover strategies must be expressed as separate plan entries, or added back later as a Run Manager or planner feature, outside the evaluated plan.
- The validator does not check the optical power budget, so a plan can validate while one of its optical hops is down at some steps; the outage shows in the run.
