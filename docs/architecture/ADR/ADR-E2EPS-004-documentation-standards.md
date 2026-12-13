# ADR-E2EPS-004: Documentation Standards from SCoE SOPs

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

The SCoE architecture practice defines ADR, TDD, arc42, ICD and C4 standards (`architecture-main` wiki) and stores them in `arc-architecture`. The challenge asks for traceable decisions and design documents.

## Decision

- Adopt ADR (Nygard), arc42, TDD (13-section template) and ICD as defined by the SOPs, under `docs/architecture/{ADR,Arc42,TDD,ICD}`.
- ADR files are named `ADR-E2EPS-NNN-slug.md` with a field table (Status, Date, Author), as in `arc-architecture`.
- A single TDD (`TDD/e2eps-tdd.md`) is updated with every decision, together with its ADR.
- Rules and principles are summarised in `docs/architecture/README.md`.

## Consequences

Documentation stays consistent with sibling repositories. Each change carries more documentation work, which is the intended trade-off.

## Traceability

`docs/architecture/README.md`, `.github/agents/docs-keeper.agent.md`.
