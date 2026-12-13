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

## Solution architecture

The E2EPS evaluates a constellation design, link types, terminals and gateways against the expected demand and SLAs. The wider Digital Twin generates the scenarios and plans it evaluates. The frontend always goes through the API Gateway and the Orchestrator, which runs a *Study* in one of two modes:

- **Mode A, design validation:** does the design meet the SLAs for the demand?
- **Mode B, plan sweep:** generate candidate mission plans, evaluate each, rank them.

![Digital Twin solution architecture](docs/diagrams/assets/systems/digital_twin/solution_architecture.png)

Explore the interactive version with `make c4-start` (view `solution_architecture`). Regenerate the image with `make c4-export`. Details: [TDD](docs/architecture/TDD/e2eps-tdd.md), [ADR index](docs/architecture/ADR/README.md).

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
| `docs/diagrams/` | C4 (LikeC4), sequence and dynamic-flow diagrams |
| `docs/architecture/` | [Guidelines](docs/architecture/README.md), ADRs, arc42, TDD (updated with every decision), ICDs |
| `src/e2eps/`, `tests/` | Python package and tests |
| `docker/`, `Makefile` | Local Docker Compose build, test and diagram targets |
| `.github/` | Copilot instructions, [agents](.github/agents/WORKFLOW.md), GitHub Actions CI |

## Status

Early design phase. Only the project skeleton exists.

## Getting started

Requires Docker. Run `make help` to list all targets.

```bash
make e2eps-check     # ruff, mypy, unit tests with coverage (same as CI)
make e2eps-run       # run the production image
make c4-start        # serve the C4 diagrams at http://localhost:5173
make c4-validate     # validate the C4 model
```

## License

See [LICENSE](LICENSE).
