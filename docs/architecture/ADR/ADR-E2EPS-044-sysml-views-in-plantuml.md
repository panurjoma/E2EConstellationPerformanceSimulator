# ADR-E2EPS-044: SysML Views of the E2EPS in PlantUML

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-17 |
| Author | Pablo Hinojosa |

## Context

Issue #24 asks for SysML views, if useful, to explain how the E2EPS modules connect, in the simplest and most visual
way. C4 shows containers and components but not typed ports, item flows or requirement traceability. A full SysML tool
(Cameo, Capella, SysML v2 pilot) is heavy to install and its models are not diffable text.

## Decision

- Four SysML-style diagrams written in PlantUML under `docs/diagrams/sysml/`:
  - `e2eps-bdd.puml`: block definition diagram of the E2EPS blocks and the libraries they use;
  - `e2eps-ibd.puml`: internal block diagram with ports and item flows typed with the real data types
    (`EntrySchedule`, `NodeStates`, `PathInputs`, `KpiReport`, `UsageSeries`, `RunResponse`);
  - `e2eps-run-activity.puml`: activity diagram of a run, with swimlanes, the validation tiers, the 422 rejection and
    the loop per plan entry;
  - `e2eps-requirements.puml`: KPI-1 to KPI-4 (capacity, throughput, availability, latency) and SCOPE-1 (physical
    modelling only), with `<<satisfy>>` links to the blocks.
- `_style.iuml` colours stereotypes by the C4 status (implemented, partial, target) and adds a legend.
- `make sysml-build` renders PNG and SVG into `docs/diagrams/sysml/out/` (git-ignored) with the pinned image
  `plantuml/plantuml:1.2025.10`, running as the host user, failing on syntax errors. The docs CI job runs it and
  uploads the images.

## Consequences

- Text sources, reviewable in PRs, rendered without local installs; same status colours as C4.
- PlantUML has no SysML semantics or model checking: the diagrams are views, kept consistent with the code and C4 by
  review.

## Alternatives Not Selected

- SysML v2 textual notation: tooling still immature for rendering.
- Cameo or Capella: licensed or heavy, binary models.
- Mermaid: no ports or requirement diagrams.

## Traceability

ADR-E2EPS-001, 043. `docs/diagrams/sysml/`, `Makefile` (`sysml-build`), `.github/workflows/docs.yml`. Issue #24.
