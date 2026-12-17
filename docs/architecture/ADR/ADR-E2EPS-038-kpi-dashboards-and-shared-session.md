# ADR-E2EPS-038: KPI dashboards tab and shared study session

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Author | Pablo Hinojosa |

## Context

Issue #18 PR 3 adds the second tab of the demo frontend (ADR-E2EPS-036), which reads back the KPIs computed by `POST /run` (ADR-E2EPS-035) and plots them. `/run` returns the `KpiReport` and per-step series:
- the report has run, carrier and terminal records, the asset report and the validation flags;
- the series cover each carrier and terminal (throughput, goodput, demand, SINR, margin, delay, MODCOD, serving path and reason) and each interface's use against its capacity.

Until now, tab 1 kept the loaded study and its results in its own state, so switching tabs lost them.

The user chose that:
- the KPI tab shares the study with tab 1;
- the time-series charts follow the shared playback step;
- asset utilisation is shown both as bars and as a heatmap;
- live editing moves to PR 4.

## Decision

- **Shared session:** the App owns the study session, made of two parts. Both tabs receive it, so switching tabs keeps everything.
  - `study/session.ts`, a pure reducer over `{parts, report, view, run}`. Replacing the files clears every result. The step offsets come from the plan view, else from the run.
  - `useStudySession`, which adds the shared playback with its step clamped to the offsets. Replacing the files pauses and rewinds.
  - API errors are handled once, in `components/callApi.ts`: busy state, error message, and the validation report of a 422.
- **KPI tab** (`components/KpiTab.tsx`):
  - **Run** posts the shared study to `/run`. A rejected plan shows its validation report; the flags of an accepted run are shown above the dashboards.
  - **Scope** selects the whole run, a carrier or a terminal of a carrier. Clicking a row of the carrier or terminal tables selects the same scope. When a new run no longer has the scope, it falls back to the whole run.
  - **KPI cards** are grouped as service, throughput, link, latency, outages and resources, with the percentiles as detail. The labels follow the backend definitions:
    - path capacity is per served terminal, so the aggregated throughput can exceed it;
    - jitter is delay p99 − p50;
    - airtime utilisation exists per carrier only.
  - **Time series** (Plotly) for the scope: throughput, goodput and scheduled demand; a timeline of the service reason and serving path per terminal; and SINR, margin and delay per terminal at the scheduled steps.
    - Every time chart marks the shared step with a vertical line. The KPI tab has its own step control, bound to the same playback as tab 1.
  - **MODCOD distribution** of a carrier or terminal, labelled from the scenario MODCOD table (bits per symbol and required SINR). The whole run mixes tables, so its distribution is not defined and the chart asks for a carrier.
  - **Asset utilisation**, one resource at a time (power, bandwidth, throughput):
    - mean and peak utilisation bars per interface, hiding unused interfaces and sorted by peak, with a 100 % capacity line;
    - a heatmap of interfaces over steps, busiest on top;
    - an interface selector showing that interface's use against its capacity.
    - Interfaces without a capacity (bandwidth) have no utilisation.
- **Code structure:** pure modules in `src/kpi/`, each with tests: `format`, `cards`, `scope`, `traces`, `modcod` and `assets`. The components only map them to Plotly through `PlotlyChart`, which now takes an explicit container height so Plotly fills the panel width.

## Consequences

- Tabs can be switched freely. The plan view and the KPI charts stay on the same step, which links what the globe shows with the KPIs at that instant.
- Live editing (PR 4) can build on the single session state: an edit replaces the parts and clears stale results.
- The scope, aggregation and labelling rules are unit-tested without a browser. Plotly rendering is mocked in Vitest, so a live check covers it.
- A run is computed again only on **Run**. The run result of a previous study is cleared when the files change, so stale KPIs are never shown.

## Alternatives Not Selected

- **Separate state per tab:** simpler, but it loses results on tab switches, and the KPI tab could not follow the plan view step.
- **A state library (Redux, Zustand):** not needed for one reducer and one hook.
- **Click on a bar to pick an interface:** Plotly click events need extra wiring that cannot be tested with the mocked Plotly; a select is accessible and testable.
- **A run-level MODCOD chart from mixed tables:** the indices of different tables mean different MODCODs, so it would mislead.

## Traceability

Related to ADR-E2EPS-020, 035, 036 and 037. Issue #18 (PR 3). TDD section 3 and the implementation status.
