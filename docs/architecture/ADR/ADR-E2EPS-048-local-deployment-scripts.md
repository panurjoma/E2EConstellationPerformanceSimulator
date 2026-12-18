# ADR-E2EPS-048: One-Command Local Deployment Scripts for Linux and Windows

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-17 |
| Author | Pablo Hinojosa |

## Context

The demo runs as two local processes (ADR-E2EPS-035, 036): the FastAPI study API under uvicorn and the Vite frontend.
Until now, setup took five or more make targets in two terminals:
- `e2eps-install`;
- `e2eps-install-assistant`;
- `e2eps-api`;
- `frontend-install`;
- `frontend-dev`.

These targets expect Poetry on PATH and a POSIX `make`, so Windows reviewers cannot use them. Reviewers of the
submission ZIP need to install and start the demo with one command on Linux or Windows. Everything must stay inside
the repository and never touch shared environments (repository instructions).

## Decision

- Add `scripts/local-deploy.sh` (Linux, bash 4.3 or later) and `scripts/local-deploy.ps1` (Windows PowerShell 5.1 and
  PowerShell 7), plus `scripts/local-deploy.cmd`, a wrapper that runs the PowerShell script from `cmd.exe` or
  Explorer with `-ExecutionPolicy Bypass`. `make local-deploy` runs the Linux script.
- Each script runs two steps:
  1. Install. Find Python 3.11 (`PYTHON`, then `py -3.11` on Windows, `python3.11`, `python3`, `python`) and create
     the untracked `.venv`. Use Poetry from PATH; when it is missing, install the pinned Poetry 1.8.5 into the
     untracked `.tools/poetry`. Run `poetry install --with assistant` against `poetry.lock` into `.venv`. Run
     `npm ci` into `frontend/node_modules`, but only when the lock file is newer than the last install.
  2. Run. Start uvicorn (`127.0.0.1`, port `E2EPS_API_PORT` or 8000, no reload) and Vite (port 5180, fixed by the
     API's CORS, `--strictPort`) straight from those environments. Pass the API URL in `VITE_E2EPS_API_URL`, wait
     for `/health` and the frontend root, and stop both process trees on Ctrl+C or when either process exits.
- Options, in Linux / Windows spelling:
  - `--install-only` / `-InstallOnly`;
  - `--skip-install` / `-SkipInstall`;
  - `--no-assistant` / `-NoAssistant`, which skips the optional Copilot SDK;
  - `--smoke-test` / `-SmokeTest`, which starts both processes, checks they answer, then stops them;
  - `-ApiPort` and `-Python` on Windows.
- Before starting, the scripts check that Node is version 20 or later and that both ports are free.
- A CI job `local-deploy` runs the smoke test on `ubuntu-latest` and `windows-latest`. This is the Windows
  verification.
- The make targets stay for development: auto-reload, the debug flow and the Docker checks.

## Consequences

- A reviewer with Python 3.11 and Node 20 gets a running demo with one command, on Linux or Windows, and nothing
  is installed outside the repository (`.venv`, `.tools`, `frontend/node_modules`, all untracked).
- A second run is idempotent: Poetry reports nothing to install and npm is skipped.
- There are two scripts to keep in step. The CI matrix catches drift in the install and start paths.
- macOS is not targeted: its default bash is 3.2, which lacks `wait -n`. PowerShell 7 can run `local-deploy.ps1`
  there.
- The scenario assistant still needs a Copilot sign-in (ADR-E2EPS-042). The rest of the demo works without it.

## Alternatives Not Selected

- Docker Compose for the demo: it needs Docker Desktop on Windows and is slower to iterate. Docker stays for the
  checks and the production image (ADR-E2EPS-003).
- One cross-platform Python launcher script: it would still need a bootstrap Python and could not create the venv it
  runs from cleanly. The shell scripts are thinner and native to each platform.
- Requiring a global Poetry install: it would change the reviewer's machine, against the repository rule.

## Traceability

ADR-E2EPS-003, 035, 036, 042, 046. `scripts/local-deploy.sh`, `scripts/local-deploy.ps1`, `scripts/local-deploy.cmd`,
`.github/workflows/ci.yml` (`local-deploy`). Issue #24.
