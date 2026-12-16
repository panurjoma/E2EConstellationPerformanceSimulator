# ADR-E2EPS-028: Plan Interference Deltas per Node Side

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-15 |
| Author | Pablo Hinojosa |

## Context

Issue #14 item 5 adds interference to the per-hop radio state built in ADR-E2EPS-027. The user chose to start with interference supplied by the plan: a predefined degradation at each node of a path, given separately for the node's transmit side and its receive side. Optical receivers have no interference, so a delta on an optical side has no meaning. ADR-E2EPS-021 had one delta per hop, and ADR-E2EPS-017 had one per step and carrier hop. This ADR replaces both of those.

## Decision

- **Schema.** `NodePath.interference` is an optional tuple with one `NodeInterference(rx_db, tx_db)` per node, in signal-flow order. Both fields are optional and must be `>= 0` dB.
  - The first node has no rx side and the last node has no tx side; values there are rejected.
  - Entries in `computed_plus_delta` or `delta_only` mode need `interference` on every path, as before.
  - Per-step variation is expressed by splitting entries (ADR-E2EPS-021).
- **Hop mapping.** Hop `i` (node `i` to node `i + 1`) takes `interference[i].tx_db` and `interference[i + 1].rx_db` (`plan_deltas_db`). A missing side is NaN in `PathTopology.tx_delta_db` and `rx_delta_db`.
- **Meaning.** A delta Δ is the SINR degradation that the side causes on its own, relative to noise: `I = N * (10^(Δ/10) - 1)`, in the hop's W/K units (ADR-E2EPS-027). The tx and rx sides of a hop add their interference powers. A lone 3 dB delta lowers C/(N+I) by 3 dB.
- **Optical.** Optical hops take no interference. The Network State Builder rejects a path with a delta on either side of an optical hop (`check_optical_deltas`), rather than ignoring it silently.
- **Modes** (`interference_mode` of the entry), in `src/e2eps/interference/delta.py` and `network/state.py`:
  - `computed`: computed interference only, so plan deltas are ignored;
  - `computed_plus_delta`: computed interference plus the plan deltas;
  - `delta_only`: plan deltas only.
- **Fixed C/I** from the scenario's link impairments (ADR-E2EPS-025) is applied in every mode. It describes the environment, not the plan.
- **Computed co-frequency interference is deferred.** No computed source exists yet, so `computed` adds no plan interference, and `computed_plus_delta` gives the same result as `delta_only`. `build_path_inputs` still accepts an external `interference_w` for the computed term.

## Alternatives Not Selected

- **One delta per hop** (ADR-E2EPS-021): it cannot tell whether a transmitter or a receiver causes the degradation, and it does not map onto the nodes the plan configures.
- **Ignoring deltas on optical hops:** simpler, but it would hide plan errors.
- **Computing co-frequency interference now:** without antenna discrimination it would overestimate I between beams. The user deferred it.

## Consequences

- Plans express interference where it arises, per node and per side. The Constraint Validator can later check the values against measurements.
- Plans that used `interference_delta_db` must move to `interference`.
- Adding computed interference later means filling the computed term; the schema and the modes stay as they are.
- This ADR supersedes the per-hop delta of ADR-E2EPS-021 and the per-step, per-carrier-hop wording of ADR-E2EPS-017.

## Traceability

Related to ADR-E2EPS-013, 016, 017, 021, 022, 025 and 027. Issue #14, item 5.
