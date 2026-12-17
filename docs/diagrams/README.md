# C4 Model Guidance

The architecture is modelled with [LikeC4](https://likec4.dev/), following the conventions of the SCoE `architecture-c4` repository.
`.c4` files are auto-discovered recursively from this folder.

## Layout

```
specification.c4          # Element kinds, tags, relationship kinds, styles
workspace.c4              # Cross-system and external elements (people, Digital Twin)
views.c4                  # Landscape view
systems/<system>/model.c4 # System-specific elements and relationships
systems/<system>/views.c4 # System views (context, container, component, dynamic)
systems/digital_twin/deployment.c4 # Local, cloud target and Azure example deployments
systems/dev_setup/model.c4 # Development setup (developer, Copilot CLI, agents, MCP, GitHub)
sysml/*.puml              # SysML-style BDD, IBD, run activity, requirements (PlantUML)
```

## Status convention (ADR-E2EPS-043)

- Element tags: `#Implemented` (green), `#Partial` (amber, a stand-in exists), `#Target` (grey, dashed border).
- Relationship kinds: solid kinds (`http`, `ndjson`, `sdk`, `inProcess`, `file`, `dev`) are implemented; dashed kinds
  (`rest`, `sse`, `jobQueue`, `stream`, `sql`, `bulk`, `feed`, `targetCall`) are target, with the technology of
  ADR-E2EPS-045.
- Views ending in `_implemented` show only what runs today; the others show the target with status colours.

## Authoring rules

- Define shared element kinds, tags and relationship kinds in `specification.c4`.
- Before using a new `#Tag`, add a matching `tag Tag` declaration to `specification.c4`.
- Define cross-system and external elements in `workspace.c4`; reference them by identifier from system models.
- Keep system-specific elements and relationships in `systems/<system>/model.c4`.
- Reuse an existing relationship kind where it fits; add a new kind only for a distinct mechanism.
- Use snake_case model identifiers (as in `architecture-c4`) and quoted display names for labels. 4-space indentation (see `.editorconfig`).
- Use C4 levels as defined in the architecture SOP: Landscape, L1 Context, L2 Container, L3 Component, plus Dynamic views for use-case flows.

## Validation

After changing `.c4` files run from the repository root:

```bash
make c4-validate   # syntax and semantic errors
make c4-build      # static site, fails if any view layout fails
make c4-start      # live server at http://localhost:5173
```

SysML views (ADR-E2EPS-044):

```bash
make sysml-build   # renders docs/diagrams/sysml/*.puml to PNG and SVG in sysml/out (pinned PlantUML image)
```

LikeC4 1.61.1 notes: deployment views reject `global style`; backward dynamic steps cannot take a `[kind]`;
`make c4-export` writes PNGs to the gitignored `assets/`.

CI runs the same checks (see `.github/workflows/docs.yml`).
