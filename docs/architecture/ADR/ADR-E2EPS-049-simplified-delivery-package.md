# ADR-E2EPS-049: Simplified Delivery Package for the 30-Minute Talk

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-18 |
| Author | Pablo Hinojosa |

## Context

The full design material is large:
- the C4 model in `docs/diagrams/` has more than 30 views (ADR-E2EPS-043);
- there are SysML views (ADR-E2EPS-044);
- the challenge deck has 33 scenes (ADR-E2EPS-047).

The challenge talk is about 30 minutes, and the brief asks for simplicity. The audience needs to see five things:
- the Digital Twin and its external connections;
- how a study runs;
- the demo;
- how the solution scales;
- how it was built.

Each item should take one picture, with only main components and connection types.

## Decision

- Add `docs/delivery/` as a separate, self-contained package. The full C4 model and the old deck stay untouched, as
  the reference material.
- `docs/delivery/diagrams/` is a small LikeC4 workspace with its own model. It has six views:
  1. `dev_setup`: the local development setup. Copilot CLI with context files, agents, problem statement memory and
     MCP servers (GitHub, Playwright), GitHub CI, the Codex reviewer, and local processes.
  2. `dt_context`: the Digital Twin context. Six subsystems (Workbench and Platform, Physical Models, E2EPS,
     Planning, Emulation, Data Platform) and the external systems, with connection types only.
  3. `e2eps_modules`: the E2EPS modules.
  4. `workflow_simplified`: a sequence diagram. User plan to KPIs, as built.
  5. `workflow_production`: a sequence diagram. Every subsystem connected, as proposed.
  6. `cloud_scaling`: a vendor-neutral cloud deployment with four scaling paths:
     - path 1: one process with vectorised numpy (today);
     - path 2: step blocks on workers autoscaled on queue depth;
     - path 3: one job per candidate plan;
     - path 4: an optional GPU pool for interference that scales to zero.
     Azure names appear only as an example note.
- One legend everywhere: built is green with a solid line, proposed is grey with a dashed line. The deployment view
  cannot use the global style in LikeC4 1.61.1. Everything in it is proposed, so it is drawn in the default colour
  and the README states this.
- Make targets:
  - `delivery-c4-preview` (port 5174);
  - `delivery-c4-validate`;
  - `delivery-c4-build`;
  - `delivery-c4-export` (PNG to `assets/`, with dynamic views rendered as sequence diagrams).
- The docs CI validates and builds the workspace.
- `docs/delivery/presentation/e2eps-delivery-2026.html` is an unbranded single-file deck. It has 11 scenes plus the
  opening and the closing:
  - three short cards;
  - the six diagrams;
  - two screenshots of the running app (Caribbean cruise plan view and KPI dashboard).
  It is built with the same manual pack pipeline as ADR-E2EPS-047.
- `docs/delivery/README.md` holds the legend, the scaling paths and a 30-minute run sheet.

## Consequences

- The talk uses six simple diagrams. The full model stays available for deep questions.
- There are two models to keep consistent. The delivery model is a summary: it adds no decision of its own, and
  every element traces to an existing ADR.
- Sequence diagrams are wide, so the deck shows them reduced and they open full screen on demand.

## Alternatives Not Selected

- Reuse the full C4 model with filtered views: element names, descriptions and many relations would still leak into
  the views, and the model would grow presentation-only tags.
- Trim the old 33-scene deck: its chapters follow the deliverables list, not a 30-minute story.

## Traceability

- Challenge brief: presentation of the solution, simplicity.
- ADR-E2EPS-043 (architecture refresh), 045 (interfaces and technologies), 046 (development record), 047
  (presentation), 048 (local deployment).
