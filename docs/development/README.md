# Development Setup and AI Workflow

This document describes how the E2EPS was built. One developer steered GitHub Copilot CLI, and the repository itself
was the shared memory between sessions. The C4 view `dev_setup_view` (`make c4-start`) shows the same setup as a
diagram (ADR-E2EPS-043). The prompts that drove the work are in the [prompt log](prompt-log.md). The decision is
recorded in ADR-E2EPS-046.

## 1. Numbers

| Item | Value |
|---|---|
| Elapsed time | 6 days (2026-12-13 to 2026-12-18) |
| Developer prompts | 127, in one Copilot CLI session resumed across days (older history compacted into checkpoints) |
| Tokens and credits | 259.9 M input tokens (97% cache reads), 2.18 M output tokens, 12,899 AI credits; see the [session report](session-report.md) |
| Issues | 14: 11 completed, 3 closed as not planned (#8, #9, #10) |
| Pull requests | 17 merged, with only one open at a time |
| Commits | About 75 non-merge commits, each with the `Co-authored-by: Copilot` trailer |
| Decisions | 52 ADRs |
| Independent review | Codex reviewer comments on every PR (14 inline findings); not all were fixed before merge, and the open ones are listed in the handoff file for triage |

## 2. Tooling

| Layer | Tool | Role |
|---|---|---|
| Agent | GitHub Copilot CLI (terminal) | Plans, edits, runs checks, commits, opens and merges PRs |
| Models | Claude Opus for the development session; Claude Sonnet (default) for the in-app scenario assistant | Reasoning and code generation |
| Python | Poetry, Python 3.11, Ruff (130 columns), mypy (strict untyped defs, pydantic plugin), pytest with xdist and coverage | Quality gates aligned with the ARC repository (ADR-E2EPS-002) |
| Frontend | Node.js, Vite, React, TypeScript, ESLint, Vitest | Demo workbench (ADR-E2EPS-036) |
| Build and run | `make` targets running in Docker (`make help`); a repo-local, untracked `.venv` and `frontend/node_modules` for fast iteration | Reproducible checks without shared environments |
| Diagrams | LikeC4 1.61.1 and PlantUML, in pinned Docker images | C4 and SysML views as code (ADR-E2EPS-001, 044) |
| CI | GitHub Actions: `ci.yml` (ruff, mypy, tests, frontend, image build) and `docs.yml` (LikeC4, SysML) | Checks every PR (ADR-E2EPS-003) |
| Review | `chatgpt-codex-connector` GitHub app | Independent review of every PR by a different model family |

## 3. What the agent knows at the start of a task

| Source | Content | When it is read |
|---|---|---|
| `.github/copilot-instructions.md` | Scope (physical modelling, no packet level), build and test commands, conventions, documentation rules, git rules | Loaded automatically with every prompt |
| Personal instructions (`~/.copilot`) | Coding preferences: pure composable functions, keyword-only arguments, tests for private functions, library-ready modules | Loaded automatically |
| `docs/challenge/` | The problem statement and the deliverables | When scoping a task or checking a deliverable |
| [Handoff file](../architecture/TDD/e2eps-implementation-status.md) | Active issue, branch and PR, the binding checklist, next steps, validation commands | First, in every new session and after compaction |
| ADRs, [TDD](../architecture/TDD/e2eps-tdd.md), [ICD](../architecture/ICD/README.md) | Decisions, the assumptions list, interfaces | On demand, by the ADR numbers the handoff file names |
| Copilot Memory | Durable facts and conventions, in user or repository scope | Shown with the prompt |
| Session state | `plan.md`, a todo table, checkpoints of compacted history, a searchable store of past turns | On demand; the prompt log was extracted from it |

## 4. Agents

There are three custom agents, defined in `.github/agents/`. [WORKFLOW.md](../../.github/agents/WORKFLOW.md) says when each one runs.

| Agent | Trigger | Output |
|---|---|---|
| `constellation-expert` | Every prompt | Satellite communications, orbital dynamics and architecture answers; designs, code, assumptions and questions for Engineering |
| `docs-keeper` | A decision is made or a design artifact changes | ADR, TDD, C4 and sequence diagrams, README |
| `reviewer` | Before every commit | Checks physics, tests and documentation consistency; rejects an implementation commit that leaves the handoff file stale |

The built-in sub-agents handled work that needs its own context:
- `explore` for parallel read-only research;
- `rubber-duck` to challenge a plan;
- `code-review` on a diff.

## 5. MCP servers and integrations

- **GitHub** (MCP server and the `gh` CLI): issues, branches, PRs, CI check runs, merges and review comments.
- **Playwright** (MCP server): drives a browser against the local workbench (`http://127.0.0.1:5180`). It clicks
  through tabs, takes screenshots and reads console errors when checking UI changes.
- **Copilot SDK**: used in the product itself, not only in the workflow. The Study builder's scenario assistant runs a
  persistent Copilot session in this repository behind the `AssistantAgent` port (ADR-E2EPS-042).

## 6. Working loop

```mermaid
flowchart LR
    I["Issue<br/>one goal, binding checklist"] --> B["Branch<br/>NN-slug"]
    B --> P["Plan<br/>plan mode, questions to the developer"]
    P --> C["Change<br/>code + tests + ADR + TDD + handoff"]
    C --> V["Validate<br/>ruff, mypy, pytest, frontend, c4, sysml"]
    V --> K["Atomic commit<br/>Copilot trailer"]
    K -->|next checklist item| C
    K --> PR["PR<br/>template, only one open"]
    PR --> R["CI + Codex review<br/>fix findings"]
    R --> M["Developer merges"]
    M --> I
```

These rules kept the work coherent:

1. **One issue, one goal.** The checklist is copied into the issue and into the handoff file, and the agent does not
   work outside it without asking. A change of scope becomes a new issue (as with #25) or an entry under future
   improvements.
2. **Questions before code.** The agent resolves ambiguous physics or scope with the developer before coding, then
   records the answer as an ADR or an assumption. Examples: airtime sharing, interference per carrier and node, the
   ellipsoid without perturbations, MODCOD selection.
3. **Decisions are documents.** Every decision gets an ADR, and the TDD is updated in the same commit. A replaced ADR
   is marked superseded, never deleted.
4. **Handoff after every change.** The implementation status file is updated in the same commit, so a new session can
   resume from that file alone.
5. **Atomic commits, sequential PRs.** Copilot writes the commit history and only one PR is open at a time. That rule
   became a hard rule after a stacked PR was opened by mistake. The developer reviews and merges.
6. **Two-model review.** Copilot (Claude) implements and Codex (GPT) reviews on GitHub. Findings are fixed in the
   same PR.

## 7. Saving tokens and time

- A new session reads the handoff file, then only the ADRs it names, instead of the conversation history.
- Instructions stay short and factual; the detail lives in ADRs and is read on demand.
- Reads are targeted (line ranges, `grep` with file globs) rather than whole files. Generated files (OpenAPI,
  `dist/`) are never read back.
- Local checks use the repo-local `.venv` and the smallest test selection; CI then runs the full suite.
- Sub-agents handle independent research, so their context does not fill the main session.
- Long sessions are compacted into checkpoints, and durable conventions go to Copilot Memory.
- Pure functions over numpy arrays make small units that are cheap to test and to explain.

## 8. Lessons

- The agent was fastest when the developer answered its questions with decisions, and slowest when it had to guess.
  Short rounds of questions and answers paid off.
- The independent reviewer raised edge cases the authoring model missed:
  - NaN noise lost in hop SINR;
  - queueing delay not summed across regenerative segments;
  - infinite delays dropped from percentiles;
  - stale API responses applied after the study changed;
  - a Copilot client left running after a failed sign-in check.
- Review findings need an explicit step in the loop: an unresolved comment on a merged PR is easy to lose. The 12
  findings are now listed in the handoff file, and the loop is to fix or reject each one, with a reply, before
  merging.
- Keeping the diagrams as code made the architecture refresh (#24) a reviewable diff instead of a redraw.
- Pinning tool versions (LikeC4, PlantUML, Python, Node) kept local runs and CI consistent.

## 9. Submission package

`make submission-zip` packages the repository for submission (ADR-E2EPS-046, 052):
- It refuses to run with uncommitted changes, so the ZIP always matches a commit. Run it on `main` after every PR is
  merged.
- It writes `dist/submission/E2EConstellationPerformanceSimulator-<sha>.zip`. `dist/` is gitignored. The ZIP root holds:
  - [`SUBMISSION.md`](SUBMISSION.md): the GitHub link, the contents and how to run;
  - `delivery/`: the talk material;
  - `session/`: the [session report](session-report.md), the prompt log and this file;
  - the clean clone with its full git history.
- Untracked environments (`.venv`, `node_modules`, `.tools`) and build outputs are never included, and the clone is repacked (`git gc --aggressive`) to keep the history small.
