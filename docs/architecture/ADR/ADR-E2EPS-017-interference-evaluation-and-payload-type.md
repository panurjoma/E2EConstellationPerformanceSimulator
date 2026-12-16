# ADR-E2EPS-017: Interference Evaluation and Payload-Type Combination Rules

| Field | Value |
|---|---|
| Status | Accepted, plan override amended by ADR-E2EPS-028 (deltas per node side) |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

ADR-E2EPS-016 first treated interference as a C/I input. The scenario owner wants an E2EPS module that computes interference between carriers (from frequency, positions and other mechanisms), with the option to give interference in the plan as a delta in dB per step. End-to-end quality also depends on whether the satellite payload is transparent or regenerative.

## Decision

**Interference Evaluator (E2EPS component) and Interference Library (E2EPS-internal, pure functions)**

- For each carrier hop and step, computes the interference power from the other active carriers using only plan and geometry data (other carriers' allocated power, frequency, bandwidth, polarisation, beam, antenna gain towards the victim). It does not depend on other carriers' performance results, so there is no circular dependency.
- Mechanisms: co-channel and adjacent-channel (spectral overlap and guard band), cross-polarisation (XPD), inter-beam and sidelobe (antenna discrimination from off-axis angles), adjacent satellites and ISL/feeder proximity, and signal-type effects (RF vs optical, which do not interfere with each other).
- Interference sums over all interferers into one I per victim hop (linear power sum).
- **Plan override.** A plan entry may carry an interference delta in dB per step and carrier hop. It is added to the computed value, or replaces it if the entry marks it as `override`. Mode: `computed` (default), `computed_plus_delta`, `delta_only`. `delta_only` is the option when no on-board computation is wanted or data is unavailable.
- Because several carriers' power enters each other's I, the cache key of a carrier hop includes the aggregate interference level (ADR-E2EPS-013, 016).
- The shared asset power remains the other coupling (ADR-E2EPS-016).

**Payload type: transparent vs regenerative (per satellite, and per ISL, in the scenario)**

| | Transparent (bent pipe) | Regenerative (on-board demodulation and remodulation) |
|---|---|---|
| Signal at the satellite | Amplified and frequency-translated; noise and interference of the first hop are carried forward | Demodulated, decoded, re-encoded and remodulated; the second hop starts clean |
| SNR combination | Noise-plus-interference adds across hops: 1 / (C/(N+I))_total = 1 / (C/(N+I))_hop1 + 1 / (C/(N+I))_hop2 (linear ratios). Intermodulation or an uplink power-control term can be added as configuration | Hops are evaluated independently, each with its own SINR and MODCOD |
| Throughput | Limited by the combined SINR and the single MODCOD that SINR supports | Minimum over the hops, each with its own MODCOD, plus on-board capacity |
| Error rate | Computed from the combined SINR | Frame error combines as 1 - (1 - FER_hop1)(1 - FER_hop2) |
| Delay | Propagation plus transponder delay | Propagation plus processing and queueing at the satellite |
| Plan interference delta | Applied on the hop where it occurs; it propagates to the end-to-end SINR through the sum rule | Applied only to the hop where it occurs |

A path with several hops is evaluated hop by hop with the rule of each satellite on the path. For a transparent path of more than two hops the sum rule extends to all hops of the transparent chain; a regenerative node starts a new chain.

References: Maral and Bousquet, *Satellite Communications Systems*, chapter on link budgets and transparent/regenerative payloads; ITU-R P.618 for propagation inputs.

**Remaining must-add computations from ADR-E2EPS-016 are assigned to components**

| Computation | Component |
|---|---|
| Positions, geometry, antenna gain with scan loss and pointing, XPD, Doppler, impairments, C and N per hop, shared power per asset | Network State Builder |
| Aggregate interference I per hop | Interference Evaluator |
| C/(N+I), payload-type combination, MODCOD selection with roll-off and implementation loss, link margin, throughput, delay, availability | Performance & SLA Evaluator |

## Consequences

- Interference is computed, which makes results more realistic but adds a cross-carrier computation per step. It is cheap compared with the link budget because it uses plan and geometry data only.
- The plan can carry or override interference, so externally produced interference estimates can be used.
- Payload type is a new scenario field per satellite and ISL.
- Supersedes the C/I-input approach in ADR-E2EPS-016.

## Alternatives Not Selected

- C/I margin input only: simple, but cannot reveal interference between specific carriers.
- Computing interference from other carriers' results: introduces dependencies between carriers and breaks parallelism.

## Traceability

ADR-E2EPS-012, 013, 015, 016; C4 `e2eps_components`; issue #5.
