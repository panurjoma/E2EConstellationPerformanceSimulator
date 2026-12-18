# ADR-E2EPS-047: Challenge Presentation as a Single-File HTML Deck

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-17 |
| Author | Pablo Hinojosa |

## Context

The challenge ends with a presentation of the solution. It covers the architecture, workflow, Digital Twin solution,
implemented modules, assumptions, limitations, questions for Engineering, development setup, AI workflow and future
improvements. The diagrams already exist as code: LikeC4 views and SysML PlantUML. The presentation should reuse them
rather than redraw them, carry no company branding, and open offline from the repository and the submission ZIP. The
internal presenter tool (`ses-design-presentation`) builds such decks from a "manual pack". A manual pack is a
`demand.json` with the chapters and scenes, a business rationale per scene and one PNG per scene. The tool exports one
self-contained HTML file. Its canonical-flow discovery targets LikeC4 1.59.4, while this repository pins 1.61.1.

## Decision

- The deck is a manual pack `e2eps-digital-twin-2026` in the presenter tool. It is not committed there.
- Its sources point at this repository, with `docs/diagrams` as the C4 model. The provenance snapshot hashes the TDD,
  the ADR index, the handoff file, the development record and the C4 views.
- It has 33 scenes in eight chapters:
  1. problem and scope;
  2. the Digital Twin solution;
  3. the E2EPS architecture;
  4. workflow and data;
  5. implemented modules (I/O defence) and demo;
  6. implementation setup and deployment;
  7. development setup and AI workflow;
  8. assumptions, limitations, questions and future improvements.

  The tool shows one progress mark per chapter, and more than eight do not fit a phone screen.
- The scene images come from three sources:
  - `make c4-export` and `make sysml-build` PNGs;
  - screenshots of the local demo: the builder with a real scenario-assistant turn, the plan view of the Caribbean
    study, and the KPI dashboard;
  - text cards rendered from the TDD and the handoff file: deliverables, module I/O, assumptions, limitations,
    questions, AI workflow and future improvements.
- The images are downscaled to at most 3200 px and palette-quantised, so every image stays within the validator's
  pixel limit and the export is about 11 MB. Images narrower than 1.8:1 are padded at the sides with their own
  background colour: the zoom view fits a diagram to its width, so taller images overflow it.
- The open decisions in the evidence dialog are:
  - the P1 to P3 priorities, still to confirm;
  - the open Codex findings;
  - the Engineering inputs Q1 to Q5;
  - computed interference;
  - the demo scale.
- The deck is unbranded (user request on PR #29). It has no logo: the tool's optional brand logo is left out of the
  build. A post-export step replaces the tool's brand font and palette in the HTML with system fonts and a neutral
  navy and teal palette, and the cards use the same palette.
- The exported file is committed as `docs/presentation/e2eps-digital-twin-2026.html`, with a README that explains
  how to open and rebuild it. The pack itself stays in the presenter tool, uncommitted unless the user decides
  otherwise.

## Consequences

- The deck opens offline from the repository or the ZIP with no server, and every diagram can be zoomed.
- The deck is a snapshot. After a diagram or a document changes, re-export the PNGs, rerun `sync:manual` and export
  again; `validate --live` fails when the snapshot is stale.
- Cards are generated text, so they must be kept in line with the TDD by hand when the deck is rebuilt.
- One binary file of about 11 MB is added to the git history.

## Alternatives Not Selected

- Slides in PowerPoint or Google Slides: diagrams would be pasted images with no zoom and no link to the sources.
- Canonical LikeC4 flow discovery in the presenter tool: it targets LikeC4 1.59.4, and the deck also needs
  SysML, screenshots and cards.
- Committing the pack to the presenter repository: not allowed without the user's approval.

## Traceability

ADR-E2EPS-001, 043, 044, 046. `docs/presentation/`. Issue #24.
