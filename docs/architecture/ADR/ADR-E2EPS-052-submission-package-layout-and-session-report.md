# ADR-E2EPS-052: Submission Package Layout and Copilot Session Report

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-18 |
| Author | Pablo Hinojosa |

## Context

ADR-E2EPS-046 defined `make submission-zip` as a clean clone of the repository with its git history. Reviewers also
need three things they can find without searching the repository:
- the talk material (`docs/delivery/`, ADR-E2EPS-049);
- the Copilot session information (prompts, models, tokens and credits);
- the GitHub link.

The ZIP must stay small: no environments and no third-party libraries.

## Decision

- Commit `docs/development/session-report.md` with the session usage. The figures are taken from the local Copilot CLI
  session store: calls, input, cache and output tokens, and AI credits, by model, agent and day. Bring the prompt log
  up to date in the same change.
- Only curated information goes into the package. Raw session exports are excluded because they contain internal paths
  and tool output.
- `make submission-zip` writes `dist/submission/E2EConstellationPerformanceSimulator-<sha>.zip`. `dist/` is inside the
  repository and gitignored. The ZIP root holds:
  - `SUBMISSION.md`, copied from `docs/development/SUBMISSION.md`: the public GitHub link, the contents, how to run and
    where to start;
  - `delivery/`: a copy of `docs/delivery/`;
  - `session/`: the session report, the prompt log, and the AI workflow as `README.md`;
  - `E2EConstellationPerformanceSimulator/`: the clean clone with `.git`.
- The ZIP is built from `main` after every PR is merged and every issue is closed. It still refuses to run on a dirty
  tree.

## Consequences

- Reviewers open `SUBMISSION.md`, then the deck in `delivery/`, without installing anything.
- `delivery/` and `session/` repeat files that are also in the clone. This adds about 5 MB, which is small next to
  the git history.
- `.venv`, `node_modules`, `.tools` and build outputs never enter the ZIP, because only tracked files are cloned.
- Usage figures are a snapshot. Calls made after the snapshot, including the final packaging step, are not counted.

## Alternatives Not Selected

- Repository clone only: complete, but reviewers would have to find the deck and the report inside `docs/`.
- Raw session export: complete, but large, and it carries internal paths and tool output.

## Traceability

- Challenge deliverables 6 (ZIP with git history) and 7 (AI workflow, prompts and token minimisation).
- ADR-E2EPS-046 (development workflow record and submission package), ADR-E2EPS-049 (delivery package).
