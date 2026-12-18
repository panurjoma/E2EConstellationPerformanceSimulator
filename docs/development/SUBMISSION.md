# E2EPS: Digital Twin 2026 Challenge Submission

- **Repository (public):** https://github.com/panurjoma/E2EConstellationPerformanceSimulator
- **Commit:** see the ZIP file name (`E2EConstellationPerformanceSimulator-<commit>.zip`).

## Contents

| Path | What |
|---|---|
| `delivery/` | Copy of `docs/delivery/`, the material for the 30-minute talk:<br>- presentation, a single HTML file: open `delivery/presentation/e2eps-delivery-2026.html` in any browser, it works offline;<br>- simplified diagrams (PNG and LikeC4 sources);<br>- run sheet |
| `session/` | Copilot session information: session report (models, tokens, AI credits), prompt log and AI workflow |
| `E2EConstellationPerformanceSimulator/` | The full repository with its complete git history (`.git`): source code, tests, ADRs, TDD, C4 and SysML diagrams, and the full presentation |

Environments and third-party libraries (`.venv`, `node_modules`) are not included. The local deployment scripts
install them on first run.

## Run the Demo

Prerequisites: Python 3.11 and Node.js 20 or later.

```sh
cd E2EConstellationPerformanceSimulator
./scripts/local-deploy.sh        # Linux
scripts\local-deploy.cmd         # Windows
```

The script creates `.venv` and `frontend/node_modules`. It then starts the API on http://127.0.0.1:8000 and the web
app on http://127.0.0.1:5180. With Docker, `make help` lists the containerised targets (`make e2eps-check` runs the
lint, type checks and tests).

## Where to Start

1. `delivery/README.md`: the talk, the diagrams and the run sheet.
2. `E2EConstellationPerformanceSimulator/README.md`: purpose, architecture, how to run, future improvements.
3. `E2EConstellationPerformanceSimulator/docs/architecture/TDD/e2eps-tdd.md`: the technical design and the mapping
   to the challenge deliverables.
4. `session/session-report.md` and `session/prompt-log.md`: how the solution was built with GitHub Copilot.
