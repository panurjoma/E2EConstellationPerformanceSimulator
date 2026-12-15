# ADR-E2EPS-024: Per-Node Packet Loss

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-15 |
| Author | Pablo Hinojosa |

## Context

Until now the Evaluator reported throughput and delay without any packet loss. ADR-E2EPS-009 planned per-link impairment profiles (delay, loss and jitter) from emulators, which are design-only. A radio frame error rate from the SINR margin would need a FER curve per MODCOD, which Engineering does not provide yet. The user asked for the simplest loss model, configured per node in the scenario. Issue #14.

## Decision

- **Input.** Each scenario node (user terminal, gateway or satellite) has a packet loss probability `loss_rate` in [0, 1], with a default of 0. It is added to the node catalogue in #14 item 2. The Network State Builder fills `PathInputs.node_loss` with one value per path node, shape (nodes,) or (steps, nodes).
- **Path loss.** Node losses are independent, so `loss_path = 1 - prod(1 - loss_node)`, computed with `e2eps_perf.sinr.combine_frame_error`. Values outside [0, 1] are rejected.
- **Serving.** The carrier towards a terminal takes the loss of its serving path. The loss is 1 when no path serves the terminal.
- **Goodput.** Lost packets still use airtime, so contention (ADR-E2EPS-023) is unchanged. Each terminal gets `goodput_bps = throughput_bps * (1 - loss_rate)`; the carrier goodput is the sum over its terminals.
- **Outputs.** `PathPerformance`, `CarrierPerformance` and `TerminalPerformance` carry `loss_rate`, and `TerminalPerformance` adds `goodput_bps`. KPI aggregation (#14 item 6) reports loss and goodput.

## Alternatives Not Selected

- **Radio FER from the SINR margin per MODCOD:** more physical, but it needs FER curves that are not available yet. It can later be combined with the node loss in the same product.
- **Loss per link type from emulator impairment profiles (ADR-E2EPS-009):** the emulators are design-only. Per-link loss can replace or add to node loss later.
- **Buffer overflow loss from a finite queue:** the M/M/1 queue has an infinite buffer, and overload is reported as infinite delay (ADR-E2EPS-023).
- **Retransmissions (ARQ) that consume extra airtime:** this is packet-level transport, which is outside the E2EPS scope.

## Consequences

- Loss is static per node over a run, unless the scenario gives a per-step array.
- Goodput and loss KPIs are available with a single scenario field.
- Loss does not change delay, MODCOD or availability.

## Traceability

Related to ADR-E2EPS-009, 017 and 023. Issue #14 (items 1, 2, 4 and 6).
