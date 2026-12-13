# ADR-E2EPS-009: Emulators as Per-Link Impairment and Demand Feeds

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

ADR-E2EPS-007 and ADR-E2EPS-008 described the emulators as a confirmation step that replays the chosen plan. The intended role is different: the emulators generate the realistic inputs the E2EPS is evaluated against (demand and traffic, delay, loss and jitter). The constellation can mix link types (RF, laser, optical) defined by the input scenario.

## Decision

- Emulators are design-only input feeds to the Scenario or to the E2EPS, not a post-hoc check.
- **Demand & Traffic Emulator:** generates demand and traffic profiles per terminal class and region and feeds the scenario demand.
- **Terminal Emulator** and **Gateway/Network Emulator:** produce delay, loss and jitter on the terminal and gateway/core sides before the E2EPS.
- **Spacecraft Segment Emulator:** produces spacecraft delay, loss and jitter (payload processing, ISL) in Study mode B.
- Impairment emulators are instantiated **per link**. The link type (RF, laser, optical) comes from the scenario, so each terminal, gateway or spacecraft link gets the emulator behaviour matching its type.
- The Orchestrator starts the emulators and keeps the clock; it does not decide their behaviour.
- The E2EPS consumes **per-link impairment profiles** (parameters or statistical distributions of delay, loss and jitter), not running emulators. The emulators and the Emulator Calibration are two ways of producing the profiles. The E2EPS can run with configured profiles only, and the emulators are outside the E2EPS (the challenge places emulation in the Digital Twin's other components and excludes packet-level behaviour from the E2EPS).
- Simulation remains the default; the emulators stay design-only (technology TBD).

## Consequences

The diagram shows what the emulators produce and where they plug in. Per-link instantiation scales with the number of links, so the emulator interface must be lightweight and driven by the scenario link catalogue. Real-time clock synchronisation remains an open question (Q6).

## Alternatives Not Selected

- Emulators as a confirmation step after plan selection: hides their role as input feeds.
- One emulator per segment regardless of link type: cannot represent mixed RF, laser and optical links.
- A single combined impairment emulator: loses the segment ownership (space, ground, user).

## Traceability

Amends ADR-E2EPS-005, 007 and 008. TDD 2.1; C4 `solution_architecture`, `mode_b_plan_sweep`, `model_flow`.
