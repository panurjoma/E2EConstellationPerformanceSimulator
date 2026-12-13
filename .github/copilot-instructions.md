# Copilot instructions

## Project
E2EConstellationPerformanceSimulator (E2EPS) assesses satellite constellation capacity, user throughput, availability and latency. It models the underlying physical aspects (orbital dynamics, dynamic RF link budgets, line-of-sight tracking, coverage geometry), **not** packet-level network transport dynamics. Keep new functionality within that physical-modelling scope.

## Current state
- The repository currently holds only `README.md`, `LICENSE` and `docs/challenge/` (the "SW Solutions Architect TechChallenge - Digital Twin 2026" PDF, which is the requirements source).
- No source code, build, test or lint tooling exists yet. Check `docs/challenge` for requirements before designing anything, and update this file when tooling and structure are added (including single-test commands).

## Conventions
- Write new functionality as modular, library-ready code with small, pure, composable functions. Pure modules take primitives, numpy arrays or callables; keep domain-model conversion in a thin adapter at the edge.
- Use keyword-only parameters (`*`) and keyword arguments at call sites for functions with several same-typed primitives or more than 2-3 parameters.
- Test private (`_`-prefixed) functions too.

## Documentation and design workflow
- Challenge diagrams are authored as C4 models. Use-case behaviour is shown with sequence diagrams and C4 dynamic flows. Render and visualize them with `make c4-serve` (LikeC4 public Docker image `likec4/likec4`, serves `docs/diagrams/` at http://localhost:5173 with live reload). Other targets: `make c4-validate`, `make c4-build`.
- Diagram sources live in `docs/diagrams/`.
- Every decision is recorded as an ADR in the ADR section under `docs/`.
- A Technical Design Document (TDD) is kept in `docs/` and must be updated every time a decision is made (alongside its ADR).

## Agents
- Agents live in `.github/agents/` (`constellation-expert`, `docs-keeper`, `reviewer`); see `.github/agents/WORKFLOW.md` for triggers. `constellation-expert` handles every prompt first.

## Git workflow
- After every self-contained change, commit it. The user pushes to remote later; Copilot owns commit history creation and commit messages, so keep commits atomic with descriptive messages.
- Include the trailer `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>`.
