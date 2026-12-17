# ADR-E2EPS-005: Digital Twin Component Decomposition

| Field | Value |
|---|---|
| Status | Accepted, amended by ADR-E2EPS-043 (subsystems and status tags) |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

The challenge asks for a Digital Twin solutions architecture that includes the E2EPS and other components for end-to-end simulation and emulation of space, ground and user assets. It must be scalable and allow different link technologies (RF, optical, laser).

## Decision

The Digital Twin has 17 runtime components, including the Event Bus infrastructure, and 2 libraries:

- **Platform:** Frontend, API Gateway, Scenario & Config Manager, Orchestrator, Data & Results Store, Mission Planner & Allocation (design-only, see ADR-E2EPS-008), Emulator Calibration (design-only, future, see ADR-E2EPS-010).
- **Models:** Orbit & Constellation, Space Segment, Ground Segment, User Segment & Traffic, E2EPS.
- **Emulation (design-only):** Gateway/Network Emulator, Terminal Emulator, Spacecraft Segment Emulator, Demand & Traffic Emulator (see ADR-E2EPS-009).
- **Libraries:** RF/Link Library (RF, optical, laser behind a link-type interface) and Path Optimisation Library.

Rules:
- Segment models stay split (Space, Ground, User). Each owns a link adapter that selects the link type and calls the shared RF/Link Library.
- Path selection (primary and alternative) is a pure library consumed by E2EPS through a thin adapter, not a runtime component.
- Orchestrator (execution, clock, mode) and Data Store (persistence) stay separate.
- The Frontend covers scenario configuration, demand and traffic, failure injection, run control and observability. Faults are applied as events by the Orchestrator and models.
- A thin API Gateway sits between Frontend and backend as the single UI contract.

## Consequences

Responsibilities are clear and independently scalable. A new link technology needs only a new link-type implementation. More components mean more interfaces to document in the ICD, and the Event Bus becomes a critical dependency.

## Alternatives Not Selected

- Standalone RF component: no path knowledge, extra hop.
- RF duplicated in each segment: inconsistent physics.
- Merged Orchestrator and Data Store: couples execution to storage.
- Path engine as a runtime service: unnecessary runtime hop for the first version.
- No API Gateway: couples the UI to internal components.

## Traceability

TDD sections 2, 4, 5; arc42 sections 3, 5, 6; C4 `digital_twin_containers`, `platform_flow`, `model_flow`; issue #3.
