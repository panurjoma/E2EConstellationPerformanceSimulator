# ADR-E2EPS-002: Python Toolchain and Quality Gates Aligned with ARC

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

The E2EPS is developed in Python and must scale from a prototype to an operational tool. The ARC repository defines the team's quality standards; keeping the same toolchain keeps code portable between repositories.

## Decision

- Python 3.11, Poetry (`pyproject.toml` + `poetry.lock`), `src/` layout, package `e2eps`.
- Ruff for lint and format (130 columns; rules B, I, E, W, F, N, T10, UP, RUF, C4, DTZ), configured in `.ruff.toml`.
- mypy with `disallow_untyped_defs`, `warn_unreachable`, `strict_equality` and the pydantic plugin, configured in `mypy.ini`.
- pytest with xdist, cov, mock and timeout; coverage gate of 80%. Private (`_`-prefixed) functions are tested too.
- Lint, mypy and tests run in Docker Compose through `e2eps-*` make targets; CI runs the same targets.
- New functionality is modular and library-ready: pure functions over primitives, numpy arrays and callables; domain conversion lives in thin adapters.

## Consequences

| Benefit | Cost |
|---|---|
| Consistent standards with ARC | Docker needed for the standard workflow |
| Strict typing catches errors in physics code early | Scientific libraries without stubs need `ignore_missing_imports` |

## Alternatives Not Selected

uv (ARC uses Poetry), local-venv-only targets (less reproducible than CI), Flake8 (superseded by Ruff).

## Traceability

`pyproject.toml`, `.ruff.toml`, `mypy.ini`, `docker/`, `Makefile`. TDD sections 9 and 11.
