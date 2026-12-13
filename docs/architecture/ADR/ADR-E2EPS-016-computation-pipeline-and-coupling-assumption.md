# ADR-E2EPS-016: E2EPS Computation Pipeline, Computation Catalogue and Coupling Assumption

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

The E2EPS evaluates a plan over many time steps. Its phases, what each computes, what is cached, and how signals interact need to be fixed. A review by the constellation expert profile found gaps in the computation list and risks in the coupling assumption.

## Decision

**Pipeline (four phases)**

1. **Pre-run validation (reject early).** Tier 0 static checks (ADR-E2EPS-014) plus a geometry pre-check over the whole plan window using the position provider (Orbit Model): line of sight, minimum elevation and visibility of every hop of every carrier path. The geometry pre-check is vectorised, and its positions are cached for the steps. If the plan is invalid the run stops, and the violation report with reasons goes back to the Frontend through the Orchestrator and API Gateway. In Mode B the candidate is skipped.
2. **Parallel step simulation.** Independent, stateless time steps (ADR-E2EPS-012). Per step, per carrier, per hop: positions, geometry, antenna gain, impairments, link budget, modulation and coding selection, delay, shared-power allocation, and the segment models (terminal, gateway, spacecraft).
3. **Per-step hard-constraint checks.** Power-derived limits (shared power budget per asset, EIRP, PFD, out-of-band, payload power) are checked on the computed values. Violations are recorded per step and flagged, not aborted (ADR-E2EPS-014).
4. **KPIs and metrics.** Capacity, throughput, delay and availability per carrier, link, terminal class and region, with the SLA verdict. Reported to the Frontend, stored in the Data Store, and emitted for dashboards.

**Computation catalogue (per step, per carrier hop)**

| Computation | Scope |
|---|---|
| Positions and geometry (range, elevation, off-boresight angles) from the position provider | Must |
| Antenna gain with scan loss, off-boresight angle, pointing error, polarisation mismatch (XPD) | Must |
| Free-space loss, gas, rain, cloud and scintillation per site, elevation and step (ITU-R based), sampled with a step-seeded random seed | Must |
| Doppler shift per hop, used in the demodulation margin and frequency checks | Must |
| Link budget: C/N, C/(N+I) with interference from the Interference Evaluator (ADR-E2EPS-017), link margin as a first-class output | Must |
| Modulation and coding selection from SINR (MODCOD threshold table), roll-off and symbol-rate efficiency, implementation loss | Must |
| Payload type: regenerative per-hop, or transparent end-to-end SNR combination | Must |
| Delay: propagation per hop, onboard processing, gateway and core, contention or queueing | Must |
| Shared power allocation per asset (see coupling assumption) | Must |
| ISL range, pointing geometry and optical link budget (pointing jitter, atmosphere for ground-optical) | Must for laser or optical links |
| Gateway and site diversity, feeder-link switching | Nice to have |
| HPA nonlinearity (backoff, intermodulation) as per-asset configuration, not computed from other carriers | Nice to have |
| Sun-in-FOV blinding, eclipse and power effects | Nice to have, needs state (excluded) |
| Rain-fade time series correlated across steps | Nice to have, needs state (excluded) |

**Inputs the E2EPS needs besides the plan**: demand per terminal and carrier (from the User Segment model), the shared-channel (contention) model, the MODCOD table, antenna patterns, and impairment profiles.

**Coupling assumption (amended by ADR-E2EPS-017).** Signals couple through (1) the asset's power, shared among the signals passing through it, and (2) interference, computed by the Interference Evaluator from plan and geometry data or given in the plan as a dB delta. Therefore:
- Each carrier's EIRP at an asset comes from the power the plan allocates to it. The sum of allocations through an asset must not exceed that asset's power budget (hard constraint).
- Interference from other carriers (co-channel, adjacent, cross-pol, adjacent satellites) is computed from the other carriers' plan data and geometry (never from their results), or supplied as a dB delta in the plan (ADR-E2EPS-017).
- Intermodulation and nonlinear backoff are per-asset configuration, not computed from the other carriers' content.
- Shared ISL, feeder and modem capacity coupling is out of scope.

**Not recomputed.** A performance result for a carrier at an asset (terminal, gateway or spacecraft hop) is computed once and reused. The cache key is the hash of the hop's inputs: positions, aggregate interference, impairment samples, carrier configuration, asset configuration, power allocated at the asset, and model versions (ADR-E2EPS-013). The same carrier-hop with the same inputs in another step or plan is a hit.

## Consequences

- A rejected plan costs only the pre-run validation, and the Frontend gets the reasons.
- The model stays tractable: no N-by-N signal interaction, which suits the caching and parallelism.
- Interference adds a cross-carrier computation per step, but it uses plan and geometry data only, so steps stay parallel.
- Doppler, antenna patterns, a MODCOD table and demand per carrier become required inputs (Engineering to provide).

## Risks (from the constellation expert review)

- Interference aggregation is a real coupling. Mitigation: computed by the Interference Evaluator, with plan-supplied dB deltas and sensitivity runs.
- Seamless reconfiguration overstates performance at handover boundaries (ADR-E2EPS-015). Mitigation: sensitivity run with a reconfiguration penalty.
- Thermal and power state couple steps over time. Excluded by ADR-E2EPS-012.

## Alternatives Not Selected

- Interference as a C/I input only: superseded by ADR-E2EPS-017.
- Run geometry checks only per step: delays rejection and wastes compute on invalid plans.

## Traceability

ADR-E2EPS-012, 013, 014, 015, 017; challenge deliverables 1 and 2; C4 `e2eps_components`, `e2eps_run_workflow`; issue #5.
