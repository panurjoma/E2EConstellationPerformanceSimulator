# ADR-E2EPS-028: Plan Interference Deltas per Node Side

| Field | Value |
|---|---|
| Status | Accepted (default mode and accepted modes amended by ADR-E2EPS-034) |
| Date | 2026-12-15 |
| Author | Pablo Hinojosa |

## Context

Issue #14 item 5 adds interference to the per-hop radio state built in ADR-E2EPS-027. The user chose to start with interference supplied by the plan: a predefined degradation at each node of a path, given separately for the node's transmit side and its receive side. It must be per carrier and node: two carriers at the same node can see different interference, because they arrive from different directions, with different power and frequency. Optical receivers have no interference, so a delta on an optical side has no meaning. ADR-E2EPS-021 had one delta per hop, and ADR-E2EPS-017 had one per step and carrier hop. This ADR replaces both of those.

## Decision

- **Granularity: per carrier, per node side and per link.** A plan entry is one carrier, and its paths carry the deltas, so every carrier has its own values at each node. Since a hop ends at a node from a given transmitter, the rx delta is also per incoming direction; for example, `t1->sat1` and `t2->sat1` may have different rx deltas at `sat1`. Deltas of different carriers never mix: each is turned into interference power with that carrier's own noise.
- **Schema.** `NodePath.interference` is an optional tuple with one `NodeInterference(rx_db, tx_db)` per node, in signal-flow order. Both fields are optional and must be `>= 0` dB.
  - A link shared by several terminal paths of one carrier is one signal, so it must have the same (tx, rx) deltas on every path, just as it must have one `tx_power_w` (`_check_shared_links`).
  - The first node has no rx side and the last node has no tx side; values there are rejected.
  - Entries in `computed_plus_delta` or `delta_only` mode need `interference` on every path, as before.
  - Per-step variation is expressed by splitting entries (ADR-E2EPS-021).
- **Hop mapping.** Hop `i` (node `i` to node `i + 1`) takes `interference[i].tx_db` and `interference[i + 1].rx_db` (`NodePath.link_deltas_db`, `plan_deltas_db`). A missing side is NaN in `PathTopology.tx_delta_db` and `rx_delta_db`.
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
- **One delta per node, shared by all carriers:** it ignores the direction, power and frequency of each carrier.
- **Ignoring deltas on optical hops:** simpler, but it would hide plan errors.
- **Computing co-frequency interference now:** without antenna discrimination it would overestimate I between beams. The user deferred it.

## Consequences

- Plans express interference where it arises: per carrier, node, side and link. The Constraint Validator can later check the values against measurements.
- Plans that used `interference_delta_db` must move to `interference`.
- Adding computed interference later means filling the computed term; the schema and the modes stay as they are.
- This ADR supersedes the per-hop delta of ADR-E2EPS-021 and the per-step, per-carrier-hop wording of ADR-E2EPS-017.

## Traceability

Related to ADR-E2EPS-013, 016, 017, 021, 022, 025 and 027. Issue #14, item 5.
