# ADR-E2EPS-034: Plan interference deltas only, by default

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Author | Pablo Hinojosa |

## Context

ADR-E2EPS-017 and 028 define three interference modes per plan entry: `computed`, `computed_plus_delta` and `delta_only`. The default was `computed`, and any other mode required deltas on every path. Computed co-frequency interference was deferred in #14, so `computed` added no plan interference and silently ignored any deltas in the plan. For the frontend demo (#18), the user moved computed interference to the future improvements and asked that only the delta version be accepted, by default.

## Decision

- `PlanEntry.interference_mode` defaults to `delta_only`. `build_path_inputs` defaults to `delta_only` too.
- A path without `interference` adds no plan interference: its missing sides are NaN, which `delta_degradation` maps to 0 dB. The fixed C/I of the scenario still applies.
- The plan schema rejects `computed` and `computed_plus_delta` with "interference_mode ... is not supported yet; use delta_only" (`SUPPORTED_INTERFERENCE_MODES`).
- The `InterferenceMode` enum and the pure `combine_interference` keep the three modes, so computed interference can be added later without changing the plan format.

## Consequences

- Plan deltas are always applied when given; no plan can ignore them by accident.
- Deltas become optional per path, so a plan with deltas on some paths only is valid. A link shared by paths of one entry still takes one value: a path without deltas counts as 0 dB on it, so it conflicts with a path that gives that link a delta.
- The golden scenario is unchanged: its only entry with deltas already used `delta_only`, and the other entries have none.
- A plan that sets a computed mode is now rejected at load time.

## Alternatives Not Selected

- Keep `computed` as the default: it hides plan deltas and suggests a capability that does not exist yet.
- Drop the computed modes from the enum: this would break the plan format when computed interference is added.

## Traceability

Amends ADR-E2EPS-017 and 028. TDD assumption A19. Issue #18 (PR 1, item 1). Computed co-frequency interference is listed under Future improvements in the implementation status.
