# ADR-E2EPS-010: Emulator Configuration and Calibration

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

The emulators (ADR-E2EPS-009) produce delay, loss and jitter per link and need parameters. In production these parameters should come from real telemetry history in a closed loop. In the Digital Twin they must be set by engineers before running a study.

## Decision

- **Today (Digital Twin):** engineers configure **emulator profiles** (delay, loss, jitter, per link type and segment) in an **emulator configuration tab** of the Frontend, before running a Study, if needed. Profiles are saved through the API Gateway with the scenario in the Scenario & Config Manager and are versioned with it.
- The Orchestrator starts each emulator per link with the profile and the link type taken from the scenario.
- **Future (production):** a design-only **Emulator Calibration** component consumes historical production telemetry and automatically adjusts the emulator profiles, weighting the most recent data more (recency-weighted, for example exponentially). It proposes new profile versions to the Scenario & Config Manager, so the same scenario schema and emulators are used in both cases.
- Production Telemetry is an external system in the diagrams.
- **Calibration inputs:** per link, delay, loss, jitter and throughput/availability, grouped by link type (RF, laser, optical) and segment; daily aggregation to start.
- **Recency weighting:** exponentially weighted statistics (mean, variance, percentiles) with a configurable half-life (default 7 days). Outliers are clipped at the 1st and 99th percentile and flagged, not silently dropped.
- **Approval:** an automatic update creates a *proposed* profile version. A Study uses only an engineer-approved version, promoted in the configuration tab, which shows the diff against the current profile. Each Study records the profile version it used.

## Consequences

Manual and automatic configuration share one profile schema, so moving to the closed loop needs no change in the emulators or the E2EPS. Automatic changes need versioning and an approval or guard rail to keep studies reproducible; approval is therefore required before use (see Decision).

## Alternatives Not Selected

- Emulator configuration hard-coded in the emulators: not adjustable per study.
- Calibration writing directly to the emulators: bypasses scenario versioning and reproducibility.

## Traceability

ADR-E2EPS-009; TDD 2.1 and 2.2; C4 `solution_architecture`, `emulator_calibration`, `mode_b_plan_sweep`.
