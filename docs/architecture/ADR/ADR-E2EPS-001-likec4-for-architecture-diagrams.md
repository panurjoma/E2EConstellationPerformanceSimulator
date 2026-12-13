# ADR-E2EPS-001: LikeC4 for Architecture Diagrams

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

The challenge requires architecture, workflow and solution diagrams. The SCoE architecture practice maintains C4 models as code in LikeC4 (`architecture-c4`), served from the public `likec4/likec4` Docker image. Diagrams as code are versioned, reviewable and consistent with sibling repositories.

## Decision

- Model all diagrams in LikeC4 under `docs/diagrams/` (Landscape, L1-L3, dynamic views for use-case flows). Sequence diagrams may also use Mermaid in Markdown.
- Pin the Docker image to `likec4/likec4:1.61.1` (initially 1.59.4, the version used by `architecture-c4`; upgraded on 2026-12-13) and run with `--no-use-dot`.
- Serve locally with `make c4-start` or `make c4-preview`; validate with `make c4-validate` and `make c4-build` (fails on layout errors).

## Consequences

| Benefit | Cost |
|---|---|
| Same tooling and conventions as SCoE | Requires Docker to render |
| Diagrams reviewed in PRs as text | Image version must be bumped deliberately |

## Alternatives Not Selected

Structurizr DSL (archived upstream in `deprecated/`), Mermaid only (no C4 levels), draw.io (not versionable as text).

## Traceability

C4 sources: `docs/diagrams/`. TDD section 5 and 13.
