# ADR-E2EPS-022: Endpoint Kinds, Signal-Flow Paths and Per-Hop Transmit Power

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-14 |
| Author | Pablo Hinojosa |

## Context

Path endpoints are of two kinds:
- **User terminals** carry one signal at a time.
- **Gateways** transmit and receive many carriers on their feeder links. Those carriers are coupled through the gateway's power.

Plan schema v1 (ADR-E2EPS-021) had no link direction and carried power only per beam, so neither the gateway coupling (ADR-E2EPS-016) nor the transmitter of each hop could be derived.

## Decision

- **Signal-flow paths with explicit terminals.**
  - `NodePath.nodes` lists real node IDs in signal-flow order, with no repeated node. Hop `i` goes from `nodes[i]` to `nodes[i + 1]`, so a path has `len(nodes) - 1` hops.
  - There is no direction field. A forward path ends at the terminal (`gw -> sat -> terminal`) and a return path starts at it (`terminal -> sat -> gw`).
- **One route per terminal.**
  - A beam holds one `TerminalRoute` per served terminal, made of the primary path followed by ordered backups. Each of these paths must start or end at that terminal.
  - Every terminal of the entry is routed on at least one beam, and every route names a listed terminal.
  - A carrier serving N terminals therefore has N routes per beam. Parts of the chain they share (for example the feeder `gw1 -> sat1`) are repeated in each path.
- **Per-hop transmit power.**
  - `NodePath.tx_power_w` gives one value per hop: the power the hop's transmitter allocates to this carrier. This is gateway HPA power on a forward feeder uplink, satellite power on a user downlink, and terminal power on a return uplink.
  - It replaces the beam-level `power_w` of schema v1.
  - Within an entry, a link shared by several terminal paths is one signal, so it must carry the same transmit power in all of them.
- **Shared power per node.**
  - `node_power_w` sums, per transmitting node and step, the power on the primary path of every beam of every active carrier. A link shared within a carrier counts once.
  - Backups are excluded because they only transmit when the primary fails.
  - This sum is the coupling of ADR-E2EPS-016. The Network State Builder scales it to each node's budget, and the tier-2 checks compare it with the budget (ADR-E2EPS-014).
- **Endpoint kind in the scenario catalogue.** Whether a node is a user terminal, a gateway or a satellite is catalogue data, not plan data. A new tier-0 rule in the Constraint Validator states that a user terminal is on at most one active carrier at a time, while gateways may carry many. Overlapping beams of the same carrier ID count as one carrier.

## Alternatives Not Selected

- A `direction` field with nodes listed from the terminal side: a node order that differs from the signal flow is error-prone.
- A reserved `@terminals` placeholder in a shared path: more compact, but less explicit about which terminal each path serves.
- Per-node power maps per path: they duplicate what per-hop power already expresses.
- Keeping power per beam only: it cannot express gateway feeder power.

## Consequences

- The evaluator works per terminal. Each terminal has its own serving path, MODCOD and capacity, and carrier contention shares airtime among terminals with different MODCODs. The share is applied as a time fraction (next Evaluator step).
- Plans become larger for carriers with many terminals. The Scenario Generator produces the paths.
- Schema v1 plans with beam `power_w` are not accepted. No plans had been stored yet.

## Traceability

Amends ADR-E2EPS-021. Related to ADR-E2EPS-014, 015 and 016. Issue #12.
