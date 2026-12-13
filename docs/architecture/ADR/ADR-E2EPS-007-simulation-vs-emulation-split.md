# ADR-E2EPS-007: Simulation and Emulation Split

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

The E2EPS is a physical-model simulator and excludes packet-level transport. The Digital Twin must also emulate ground and user assets.

## Decision

- Simulation (E2EPS and models) runs on a discrete time step, faster or slower than real time. It is the default and the only mode in the first implementation.
- Emulation (Gateway/Network, Terminal and Spacecraft Segment Emulators) runs against a real-time clock with real protocols and impairments.
- The Orchestrator selects the execution mode (simulation or emulation) per run, independent of the Study mode A/B in ADR-E2EPS-008, and owns the clock. Emulators receive time-step state and faults through Redis Streams and feed measured behaviour back to E2EPS.
- Emulators are design-only for now (technology TBD). Their role as per-link input feeds is refined in ADR-E2EPS-009.

## Consequences

The first implementation stays small. Mixed mode needs clock synchronisation, which is an open question.

## Alternatives Not Selected

- Emulation-only: too slow and costly for constellation-wide studies.

## Traceability

TDD sections 2, 5; C4 `mode_a_design_validation`, `mode_b_plan_sweep`, `model_flow`.
