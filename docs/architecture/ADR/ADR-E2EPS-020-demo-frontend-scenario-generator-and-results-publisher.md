# ADR-E2EPS-020: Demo Frontend, AI-Assisted Scenario Generator and Results Publisher Scope

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-14 |
| Author | Pablo Hinojosa |

## Context

To demonstrate the E2EPS in the interview, the results must be plotted and scenarios must be easy to create. The Results & Metrics Publisher already exists in the design (ADR-E2EPS-012); a demo frontend and a scenario generator are added, and the contention rule in the plan is made concrete.

## Decision

- **Results & Metrics Publisher.** Implemented as an E2EPS component. It reduces step results into KPIs and emits the time series, per-link and per-geographic-cell data that the frontend plots (heatmaps and dashboards).
- **Demo frontend.** A local React application (Vite and TypeScript, a plotting library and a map or heatmap layer), for the demo only. It plots Publisher data, runs scenarios and hosts the scenario generator conversation. React is chosen over a Python UI for scalability and map and heatmap support.
- **Scenario Generator.** A Python backend service behind the API Gateway, integrated in the frontend. It is a thin wrapper over an AI provider session. Only a Copilot adapter is built now; Claude and OpenAI adapters can be added behind the same interface.
  - It asks only about significant design choices: constellation altitude, number of satellites, payload type (transparent or regenerative), number of terminals, their distribution and their types.
  - It generates the route of each signal: the ordered nodes (ground and space) of every carrier path, with overlapping beam paths for a carrier ID where requested, consistent with the plan model (ADR-E2EPS-015).
  - It proposes impairment options and link modelling.
  - Static configurations and models (payload, antennas or arrays and the signal processing) are generated in the simplest form possible.
  - Every generated value is validated against realistic ranges before the scenario is stored; out-of-range values are rejected or clamped and reported.
  - It is guided by two expert personas: a constellation design expert and a fleet constellation expert.
  - These choices are part of the scenario model.
- **Visual tool.** The frontend represents the scenario visually and reproduces it step by step in time:
  - the chosen constellation (satellite positions moving over the time steps), gateways and terminal endpoints on a map or globe;
  - the carriers in the plan and their paths, highlighted over the moving network;
  - one page per carrier with its basic configuration (ID, frequency, bandwidth, power, beam, path, terminals and shares, payload type of its hops) and its KPIs;
  - a time control (play, pause, step, speed) driven by stored step results and ephemeris, so replay needs no recomputation.
- **Contention in the plan.** Each terminal (or member of a shared resource) has a percentage share. It receives at most its demand, and capacity it does not use is redistributed in proportion to the shares of the others (library `share_capacity_bps`, ADR-E2EPS-019). Shares of one resource add up to at most 100%. Amended by ADR-E2EPS-023: the share is a fraction of carrier airtime (time or bandwidth), and each terminal gets it at its own capacity.
- **Separate issues.** The Results Publisher, the Scenario Generator and the frontend are each built under their own issue.

## Alternatives considered

- A Python UI (Streamlit or Dash): faster to start, less suited to maps and growth.
- Generator inside the frontend process: simpler, but couples the AI provider session to the UI.
- Contention in proportion to demand or hard reservation: simpler or stricter, but ignore the planned percentages.

## Consequences

- The scenario model gains fields for generator choices, and the generated static models need range tables per parameter.
- The AI provider is replaceable; no provider-specific code outside the adapter.
- Generated content is never trusted without validation, so the generator output can be reproducible and testable with a fake provider.
