# Copilot instructions

## Project
E2EConstellationPerformanceSimulator (E2EPS) assesses satellite constellation capacity, user throughput, availability and latency. It models the underlying physical aspects (orbital dynamics, dynamic RF link budgets, line-of-sight tracking, coverage geometry), **not** packet-level network transport dynamics. Keep new functionality within that physical-modelling scope. Requirements source: `docs/challenge/` (Digital Twin 2026 technical challenge).

## Build, test and lint
Standards mirror the ARC repository (Poetry, Ruff, mypy, pytest, Docker Compose make targets). Everything runs in Docker through `make`; run `make help` to list targets. Deployment is local only (Docker Compose); there is no Kubernetes/Helm.

```sh
make e2eps-check        # ruff + mypy + unit tests with coverage (what CI runs)
make e2eps-lint         # ruff check and format --check
make e2eps-mypy
make e2eps-unit-test
make e2eps-unit-test-coverage   # 80% coverage gate, reports in reports/
make e2eps-single-test TEST="tests/test_package.py::test_package_is_importable_and_versioned"
make e2eps-build && make e2eps-run   # production image
```

- Config: `pyproject.toml` (Poetry, py3.11, `src/e2eps`), `.ruff.toml` (130 cols), `mypy.ini` (strict untyped-def rules, pydantic plugin), `docker/Dockerfile` (stages `e2eps-prod`, `e2eps-test`).
- For fast iteration outside Docker, use the untracked repo-local `.venv` created by `make e2eps-install` (`.venv/bin/ruff`, `mypy`, `pytest`, `uvicorn`). npm packages live in the untracked `frontend/node_modules/`. Keep environments inside the repo; do not install into shared environments.
- After editing `pyproject.toml` dependencies run `poetry lock` and commit `poetry.lock`.

## CI (GitHub Actions)
`.github/workflows/ci.yml` runs the lint, mypy, test and image-build make targets on PRs and `main`; `.github/workflows/docs.yml` runs `make c4-validate` and `make c4-build` for `docs/diagrams/**`. They are adapted from ARC's Azure DevOps pipelines (no Helm, ACR, Sonar or release stages, see ADR-E2EPS-003).

## Conventions
- Write new functionality as modular, library-ready code with small, pure, composable functions. Pure modules take primitives, numpy arrays or callables; keep domain-model conversion in a thin adapter at the edge.
- Keep class attributes to configuration and long-lived values; pass per-call data as arguments so instances stay stateless.
- Use keyword-only parameters (`*`) and keyword arguments at call sites for functions with several same-typed primitives or more than 2-3 parameters.
- Test private (`_`-prefixed) functions too.
- Performance matters (heavy spatial/physics computation): prefer plain arrays and vectorizable functions, and avoid repeated model-to-model conversions.

## Documentation and design workflow
Standards follow the SCoE SOPs (`architecture-main`) and `arc-architecture`; the rules are in `docs/architecture/README.md`.
- C4 diagrams are LikeC4 sources in `docs/diagrams/` (`specification.c4`, `workspace.c4`, `views.c4`, `systems/<system>/{model,views}.c4`); authoring rules in `docs/diagrams/README.md` (declare tags in the spec, snake_case identifiers, 4-space indent). Use-case behaviour is shown with C4 dynamic views and sequence diagrams.
- Serve with `make c4-start` (http://localhost:5173), `make c4-preview`; check with `make c4-validate` and `make c4-build`. Image is pinned to `likec4/likec4:1.61.1`.
- Every decision is an ADR in `docs/architecture/ADR/` named `ADR-E2EPS-NNN-slug.md` (template `ADR-TEMPLATE.md`, listed in the ADR `README.md`; never delete, supersede).
- The TDD `docs/architecture/TDD/e2eps-tdd.md` is updated in the same change as each ADR. arc42 lives in `Arc42/`; cross-system interfaces are defined only in `ICD/`.

## Agents
- Agents live in `.github/agents/` (`constellation-expert`, `docs-keeper`, `reviewer`); see `.github/agents/WORKFLOW.md` for triggers. `constellation-expert` handles every prompt first.

## Git workflow
- After every self-contained change, commit it. The user pushes to remote later; Copilot owns commit history creation and commit messages, so keep commits atomic with descriptive messages.
- Include the trailer `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>`.
- **Hard rule: never open a pull request while another PR is still open.** Before `gh pr create`, check `gh pr list --state open`; if any is open, keep committing and pushing on the branch and wait for the user to merge the open PR first. Do not stack PRs.
- **Handoff: after each implementation change, update `docs/architecture/TDD/e2eps-implementation-status.md` in the same commit** (done, next steps in order, open questions, active branch and PR) so a new session can pick up the work from that file alone. Start every new session by reading it.
