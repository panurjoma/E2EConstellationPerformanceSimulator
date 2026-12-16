# ADR-E2EPS-033: Simple Constraint Validator

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Author | Pablo Hinojosa |

## Context

ADR-E2EPS-014 defines three tiers of hard constraints: tier 0 static references, tier 1 geometry over the plan window, and tier 2 per-step budgets. Until now the pipeline only checked plan references (`check_references`) and the run window. A plan whose primary paths had no geometry still ran, and the outage showed up as `HOP_DOWN` in the KPIs. Issue #16 asks for the simplest validator that covers references, geometry and power budgets, with no spectrum, capability, PFD, EIRP-density or thermal rules.

## Decision

Add a `src/e2eps/validation/` package with one module per tier and one entry point. The user confirmed the following choices.

- **Tiers and actions.** Tier 0 and tier 1 reject the plan; tier 2 only flags it, because the Network State Builder already scales an over-budget antenna down (ADR-E2EPS-027).
- **Tier 0, references** (`references.py`):
  - unknown carrier, unknown path nodes, terminals that are not user terminals;
  - hops no interface pair can carry (`hop_link` raises, for example ground to ground);
  - a user terminal on more than one carrier at the same step (ADR-E2EPS-022);
  - no plan entry inside the run window.
- **Tier 1, geometry** (`geometry.py`), on **primary paths only**, because backups exist to cover a failed primary. Each distinct primary link of an entry is checked at the entry's steps:
  - line of sight;
  - elevation of the ground end at or above its `min_elevation_deg`;
  - **scan limit**: off-axis angle at or below `max_scan_deg` at each phased-array end of an RF hop (user choice; dishes track anywhere).

  The checks reuse the Network State Builder's helpers (`geometry_up`, `hop_min_elevation_rad`, `scan_reachable`), so a valid plan has no geometric `HOP_DOWN` on its primary paths. Optical range and receiver sensitivity stay link-budget outcomes, not tier 1 rules.
- **Tier 2, power budgets** (`power.py`): the requested RF power per transmitting antenna (`rf_power_w`, summed over primary paths) against its `power_budget_w`, using a pure `over_budget` helper.
- **Aggregated violations.** There is one `Violation` per element and rule, not one per step. It holds the first failing step, the number of failing steps, and the worst measured value against the limit (degrees for angles, W for power).
- **Entry points:**
  - `validate_plan(plan, scenario, time_base, *, position_provider=None) -> ValidationReport` runs tier 0, then tiers 1 and 2 only when tier 0 passes;
  - `run_simulation` validates first with the run's provider (ADR-E2EPS-032) and raises `PlanRejectedError(ValueError)` carrying the report;
  - a valid run keeps the report in `KpiReport.validation`, so tier 2 flags reach the JSON.
- **CLI:**
  - `python -m e2eps validate --plan P --scenario S --time-base T [--out]` prints the verdict and one line per violation (`reject` or `flag`), and exits 0 when valid, 1 when rejected;
  - `run` exits 1 and prints the rejections on stderr;
  - exit 2 still means invalid or unreadable inputs.

## Consequences

- Invalid plans fail fast with every reason at once, instead of producing outage KPIs.
- The golden scenario had to become valid:
  - ut2 now moves from c1 (0–150 s) to c2 (150–300 s) instead of overlapping;
  - c1's second entry ends at 260 s, before sat1's user antenna passes its 40° scan limit;
  - ut1's first-entry primary is an optical feeder from ogs1, with a 1400 km range, so the RF backup serves while it is out of range;
  - sat1's user-antenna overload stays as the tier 2 flag.

  The old timings are kept as rejected-plan tests.
- The validator runs the geometry once more than the evaluation does. This is acceptable for the demo; the Run Manager's step cache can share it later.
- The C4 target still shows per-step checks (EIRP, PFD, out-of-band) that are not implemented; the TDD marks the demo subset.

## Alternatives Not Selected

- **Validate backups too:** this would reject plans whose backups correctly cover only part of the window.
- **One violation per step:** too large for long runs and hard to read; the step range and worst value are enough to act on.
- **Scan limit as a link-budget outcome only:** it is a hard pointing limit known before the run, so the user chose to reject it.
- **Reject tier 2:** power overload is a soft degradation that the builder already handles by scaling.

## Traceability

Implements ADR-E2EPS-014 (simple subset) and uses ADR-E2EPS-022, 026, 027, 031 and 032. Issue #16.
