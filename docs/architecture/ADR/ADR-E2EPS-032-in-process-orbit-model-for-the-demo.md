# ADR-E2EPS-032: In-Process Orbit Model for the Demo

| Field | Value |
|---|---|
| Status | Accepted; the gRPC target is superseded by ADR-E2EPS-045 (precomputed ephemeris cache) |
| Date | 2026-12-16 |
| Author | Pablo Hinojosa |

## Context

ADR-E2EPS-006 sets gRPC as the integration style from the E2EPS to the Orbit & Constellation Model. ADR-E2EPS-026 and 031 left it open whether the demo would call a separate Orbit Model service or compute positions in process. The E2EPS already has an in-process `keplerian_provider` behind the `PositionProvider` interface, and the pipeline accepts any provider.

## Decision

The user chose in-process positions for the demo, to avoid network delay.

- The E2EPS computes node positions in process with `keplerian_provider` (WGS-84, circular unperturbed orbits, ADR-E2EPS-026). This is the default of `run_simulation`.
- No Orbit Model service or gRPC client is built for the demo.
- gRPC stays the integration style of the target architecture. A remote Orbit Model can later be added as another `PositionProvider` without changing its callers.

## Consequences

- No extra service, network hop or serialisation of ephemerides in the demo. Position computation runs in the same process as the link budget.
- The Constraint Validator (tier 1 geometry) uses the same provider as the run, so validation and evaluation see the same geometry.
- The C4 target model still shows the Orbit Model as a separate container; the TDD marks the demo deviation.

## Alternatives Not Selected

- **gRPC Orbit Model service now:** adds a network hop per run and a service to deploy, with no accuracy gain over the in-process orbits.
- **Precomputed ephemeris files:** an extra pipeline step and storage format that the demo does not need.

## Traceability

Related to ADR-E2EPS-006, 026 and 031. Answers the open question of the #14 handoff. Issue #16.
