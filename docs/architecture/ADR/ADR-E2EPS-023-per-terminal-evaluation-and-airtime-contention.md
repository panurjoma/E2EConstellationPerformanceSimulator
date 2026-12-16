# ADR-E2EPS-023: Per-Terminal Evaluation and Airtime Contention

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-15 |
| Author | Pablo Hinojosa |

## Context

Since ADR-E2EPS-022, every terminal of a carrier has its own routes, so each terminal has its own serving path, SINR and MODCOD. The terminals of one carrier therefore see different capacities. Before this ADR, contention split one carrier capacity by plan share (ADR-E2EPS-020). That is ambiguous when MODCODs differ: the worst-case capacity underestimates good terminals, and the best-case capacity gives poor terminals more than their link can carry. Issue #14, item 1.

## Decision

- **Per-terminal evaluation.**
  - Each terminal's paths (its overlapping beams, then primary and backups) go through `evaluate_path`. Then `evaluate_carrier` picks the first available path for that terminal.
  - The result is the terminal's capacity `C_t`: the rate it would get with the whole carrier at its own MODCOD.
- **Airtime share.**
  - The plan `share` of a terminal is a fraction of the carrier's resource, either time (TDM, for example a DVB-S2 forward link) or bandwidth (FDMA or MF-TDMA). It is not a fraction of a single bit rate.
  - Terminal `t` needs `demand_t / C_t` of the airtime. Airtime is split by share, capped at that need, and unused airtime is reused by the others in proportion to their shares (`share_capacity_bps` on a unit resource).
  - Throughput is `fraction_t * C_t`. The library function is `e2eps_perf.contention.share_airtime`.
  - A terminal without a serving path uses no airtime, so its share is freed for the others.
- **Terminal delay.**
  - Delay is the serving path's propagation plus processing (`base_delay_s`), plus M/M/1 queueing of the terminal's demand.
  - The queue's service rate is `C_t` times the airtime the other terminals leave free (`available_rate_bps`). When demand reaches that rate, the delay is infinite (saturated).
- **Outputs.** `evaluate_terminals` returns per step and terminal: serving path, `C_t`, airtime fraction, throughput, delay, availability and reason code. The carrier throughput is the sum over its terminals.
- **Replacement.** `serve_terminals`, which split capacity by share, is replaced.

## Alternatives Not Selected

- **Capacity share of the worst-terminal capacity:** wastes capacity for good terminals.
- **Capacity share of the best-terminal capacity:** gives poor terminals rates their link cannot carry.
- **One MODCOD per carrier (worst terminal):** matches a broadcast-only carrier, not adaptive coding and modulation (ACM).
- **Queueing on the carrier as a whole:** hides per-terminal congestion.

## Consequences

- Throughput reflects each terminal's link quality. When all terminals share a MODCOD, the result is the same as a capacity share.
- The plan `share` field is documented as a resource (time or bandwidth) fraction.
- MODCOD switching overhead and frame packing efficiency are not modelled.

## Traceability

Amends the contention rule of ADR-E2EPS-020 and assumption A6. Related to ADR-E2EPS-015, 019 and 022. Issue #14.
