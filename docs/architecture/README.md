# Architecture Documentation

Documentation standards follow the SCoE Standard Operating Procedures (`architecture-main` wiki) and the layout used in `arc-architecture`.
C4 diagram sources live in [`../diagrams`](../diagrams/README.md).

## Document types

| Type | Folder | Scope | Created when |
|---|---|---|---|
| ADR | [`ADR/`](ADR/README.md) | One significant decision (Nygard format) | Every decision that affects technology, structure, contracts or constrains future options |
| arc42 | [`Arc42/`](Arc42/arc42-e2eps.md) | The whole system; one living document | Once, then updated as the system evolves |
| TDD | [`TDD/`](TDD/e2eps-tdd.md) | A specific piece of work | New module/container, complex feature, cross-container flow |
| ICD | [`ICD/`](ICD/README.md) | An interface crossing a system boundary | New or changed cross-system interface; source of truth for the contract |
| C4 | [`../diagrams/`](../diagrams/README.md) | Landscape, L1-L3, dynamic views | Any structural or behavioural change |

## Rules

- Every decision gets an ADR **and** the TDD is updated in the same change.
- ADRs are never deleted. A replaced ADR gets status `Superseded by ADR-E2EPS-NNN` and links to its replacement.
- Files are named `ADR-E2EPS-NNN-short-slug.md` (sequential, zero-padded) and listed in [`ADR/README.md`](ADR/README.md).
- A technology not yet recorded needs an ADR before it is adopted.
- Cross-system interfaces are defined only in an ICD; the TDD describes this system's side and references the ICD, never redefines it.
- Architecture is captured in structured, versioned, traceable artefacts. Sketches are thinking tools, not deliverables.
- Documents are Markdown, peer-reviewed through a pull request, and carry traceability links (ADR, TDD, C4 views, ICD, work items).

## Definition of done for documentation

A deliverable is complete when it follows the template, is stored in the correct folder, has been reviewed via PR, and all traceability links are in place.

## Architectural principles (priority order)

1. Security by design
2. Loose coupling, high cohesion
3. API-first (OpenAPI for HTTP services)
4. Infrastructure as Code where applicable
5. Observable systems (structured logs, metrics, traces)
6. Build for failure
7. Prefer managed services
8. Data sovereignty

## Documentation traceability

```mermaid
graph LR
    ARC42[arc42] -->|detailed by| TDD
    ARC42 -->|interfaces in| ICD
    TDD -->|maps to| CODE[Code]
    TDD -->|links to| ADR
    TDD -->|references| C4[C4 views]
```
