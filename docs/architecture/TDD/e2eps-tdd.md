# TDD: E2EPS - End-to-End Performance Simulator

Updated with every decision (see [ADR index](../ADR/README.md)). Sections follow the SCoE TDD template; unfinished sections are marked TBD.

## 1. Document Control

| Field | Value |
|---|---|
| Version | 0.1 (draft) |
| Status | Draft |
| Author | Pablo Hinojosa |
| Parent arc42 | [arc42-e2eps](../Arc42/arc42-e2eps.md) |
| Related ADRs | ADR-E2EPS-001, 002, 003, 004 |

## 2. Scope and Overview

- In scope: physical modelling of the Rivada 600 constellation (orbital dynamics, dynamic RF link budgets, line-of-sight tracking, coverage geometry) to assess capacity, user throughput, availability and latency.
- Out of scope: packet-level network transport dynamics.
- C4 views: [`docs/diagrams`](../../diagrams/README.md) (`e2eps_context`).
- Key decisions: see ADRs above.

## 3. UI/UX

TBD.

## 4. API Contracts and Data Model

TBD. Cross-system interfaces are defined in [ICD](../ICD/README.md) only.

## 5. Sequence Diagrams

TBD. Use-case flows are C4 dynamic views or Mermaid sequence diagrams.

## 6. Configuration and Environment

Local Docker Compose only (ADR-E2EPS-003).

## 7. Error Handling and Resilience

TBD.

## 8. Logging, Monitoring, and Alerting

TBD (structured logs expected, per architectural principles).

## 9. Deployment and Infrastructure

- Local: `make e2eps-build`, `make e2eps-run`; diagrams via `make c4-start`.
- CI: GitHub Actions (`ci.yml`, `docs.yml`). No Kubernetes (ADR-E2EPS-003).

## 10. Security

TBD.

## 11. Testing Strategy

- pytest (unit), 80% coverage gate, private functions tested, mypy strict, Ruff (ADR-E2EPS-002).
- Run: `make e2eps-check`; single test: `make e2eps-single-test TEST="tests/test_package.py::test_name"`.

## 12. Dependencies

Python 3.11, numpy 1.26.4, pydantic 2.5.3 (pinned in `pyproject.toml`); `likec4/likec4:1.59.4` for diagrams.

## 13. Traceability

ADRs: [index](../ADR/README.md). C4: `docs/diagrams/`. Challenge: `docs/challenge/`.

## Assumptions and Open Questions for Engineering

TBD.
