# E2EConstellationPerformanceSimulator
The **E2EPS** (End-to-End Performance Simulator) assesses how well a satellite constellation performs, before and while it is built. It is part of the wider **Digital Twin** tool suite for the Rivada 600 constellation.

## What it answers

| Question | Metric |
|---|---|
| How much traffic can the constellation carry? | **Capacity** |
| What data rate does a user actually get? | **User throughput** |
| How often is service available to the user? | **Availability** |
| How long does data take from user to ground? | **Latency** |

## How it works

The E2EPS models the **physics** of the constellation, not packet-by-packet network behaviour: orbits, radio link budgets, line of sight and coverage geometry.

```mermaid
flowchart LR
    A[Orbital dynamics<br/>where are the satellites?] --> B[Line of sight and coverage<br/>who sees whom?]
    B --> C[Dynamic RF link budget<br/>how good is each link?]
    C --> D[Performance KPIs<br/>capacity, throughput,<br/>availability, latency]
```

## Scope: three segments

```mermaid
flowchart LR
    U[User Segment<br/>user terminals] <--> S[Space Segment<br/>satellites and payload] <--> G[Ground Segment<br/>gateways, network stations, cloud]
```

> First version: a high-level overview. Each part of the constellation will be added as the design progresses.

## Repository map

| Path | Content |
|---|---|
| `docs/challenge/` | Original technical challenge (requirements) |
| `docs/diagrams/` | C4, sequence and dynamic-flow diagrams |
| `docs/` (ADR section) | Architecture Decision Records |
| `docs/` (TDD) | Technical Design Document, updated with every decision |
| `.github/agents/` | Copilot agents and their [workflow](.github/agents/WORKFLOW.md) |

## Status

Early design phase. No code yet.

## Visualize the diagrams

Requires Docker. Run `make c4-serve` and open http://localhost:5173 (sources in `docs/diagrams/*.c4`).

## License

See [LICENSE](LICENSE).
