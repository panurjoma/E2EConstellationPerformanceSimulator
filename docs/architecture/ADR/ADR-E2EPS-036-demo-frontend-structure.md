# ADR-E2EPS-036: Demo frontend structure and the plan view tab

| Field | Value |
|---|---|
| Status | Accepted (globe partly superseded by ADR-E2EPS-037) |
| Date | 2026-12-16 |
| Author | Pablo Hinojosa |

## Context

ADR-E2EPS-020 chose a local React demo frontend (Vite, TypeScript, a plotting library and a map layer). Issue #18 needs two tabs on top of the local API (ADR-E2EPS-035):
- tab 1 shows the scenario and plan picked from JSON files;
- tab 2 runs the study and plots the KPIs.

Tab 2 comes in #18 PR 3. The frontend runs as a separate local process with no Docker. It must follow the repository conventions: small, pure, tested modules and the 80% coverage gate.

## Decision

- **Location and tooling:** `frontend/`, run with local npm on Node 20.
  - Exact versions are pinned (`.npmrc` `save-exact`, committed `package-lock.json`).
  - Main packages: React 19, Vite 6, TypeScript 5.9 (strict, `noUncheckedIndexedAccess`), ESLint 9 with typescript-eslint, and Vitest 3 with jsdom and Testing Library.
  - Vitest 4+, jsdom 27+ and jest-dom need Node 22 or later, so they are not used.
  - `node_modules/`, `dist/` and `coverage/` stay untracked inside the repo.
- **Plotting:** `plotly.js-dist-min` 3.7 for the globe and, in PR 3, the charts. It is wrapped in a thin `PlotlyChart` component (`Plotly.react`, then `purge` on unmount). The `react-plotly.js` wrapper is not used.
- **Structure:** pure modules hold the logic, and the components stay thin.
  - `src/api/`: typed client and the API types.
  - `src/study/`: JSON loading and carrier lookups.
  - `src/planView/`: frame positions, Plotly traces and layout, the playback reducer and formatting.
  - `src/validation/`: report lines.
  - `src/components/`: thin React views.
  - The client takes an injected `fetch` and the base URL.
  - Tests sit next to each module, and Plotly is mocked in the test setup.
- **Configuration:**
  - the API URL comes from `VITE_E2EPS_API_URL` (default `http://127.0.0.1:8000`);
  - the dev server runs on `127.0.0.1:5180` (strict port), the origin the API allows by CORS.
- **Study input:**
  - three file pickers, for the scenario, plan and time base;
  - a **Load example** button for the golden study bundled in `frontend/public/examples/`;
  - replacing a file clears the previous report and view.
- **Tab 1 flow:**
  - **Validate** calls `/validate` and lists rejections (tiers 0 and 1) and flags (tier 2).
  - **Show plan view** calls `/plan-view`. When the plan is rejected, the API returns the report with the 422 error, and the tab shows that report.
- **Plan view:**
  - **Map:** an orthographic globe, with a toggle to a flat equirectangular map. It is centred on the circular mean of the ground nodes and zoomed to fit every node at step 0.
  - **Paths:** primary paths are solid lines and backup paths are dashed, one colour per carrier. Selecting a carrier highlights it, fades the others (opacity 0.2) and shows its configuration and plan entries.
  - **Step control:** previous and next buttons, play and pause, a step slider, and speeds 0.5× to 8×. Playback runs at one step per second divided by the speed.
- **Make and CI:**
  - make targets: `frontend-install` (`npm ci`), `frontend-dev`, `frontend-lint` (ESLint and `tsc`), `frontend-test` (coverage), `frontend-build` and `frontend-check`;
  - a `frontend` CI job runs `make frontend-install` and `make frontend-check` on Node 20.

## Consequences

- **Internet needed for the map:** Plotly loads its world topojson from `cdn.plot.ly`, so the map needs internet access. Without it, the nodes and paths are drawn without coastlines.
- **Large bundle:** about 5 MB, mostly Plotly. This is acceptable for a local demo, and the Vite chunk warning limit is raised to match.
- **CI:** frontend checks run without Docker, unlike the Python targets.
- **No backend logic in the browser:** positions and validation stay in the backend (ADR-E2EPS-035).

## Alternatives Not Selected

- **CesiumJS or deck.gl globe:** heavier and needs its own asset setup. Plotly serves both the globe and the KPI charts.
- **`react-plotly.js`:** an extra wrapper with outdated typings. Calling `Plotly.react` directly is simpler.
- **Run the frontend in Docker:** the user chose local processes for now.
- **Node 22 and the latest Vitest, jsdom and jest-dom:** the environment provides Node 20.

## Traceability

ADR-E2EPS-037 replaces the Plotly orthographic globe with a globe.gl 3D view (the flat map stays Plotly) and fits the flat map to the ground nodes only. Related to ADR-E2EPS-002, 020 and 035. Issue #18 (PR 2). TDD sections 3, 9 and 12 and the implementation status.
