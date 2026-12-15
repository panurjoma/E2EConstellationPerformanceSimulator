# E2EPS Performance Library: Implementation Plan

Issue: #7. Decision record: [ADR-E2EPS-019](../ADR/ADR-E2EPS-019-perf-library-separate-package.md). Related: ADR-E2EPS-013, 016, 017.

## 1. What it is

The Performance Primitives Library (`perf_library`) is a set of pure, stateless, vectorised functions that turn per-hop radio quality into service performance. It is called in-process by the Performance & SLA Evaluator and used only by the E2EPS.

| | Description |
|---|---|
| Inputs | C, N and I per hop (from the Network State Builder and Interference Evaluator); payload type per hop; MODCOD table, roll-off and implementation loss; demand per carrier; propagation and processing delays; availability mask from faults; carrier ID with its overlapping beam paths; shared-channel membership |
| Outputs | End-to-end SINR; selected MODCOD, link margin and throughput; capacity; delay; availability; contention shares; diagnostics (limiting hop, margin, MODCOD index, reason codes) |
| Connections | Called by the Performance & SLA Evaluator. It calls no other component and does no I/O. Results flow Evaluator, Results Publisher, observability |

## 2. Layers (inner first)

1. `e2eps_perf` core: pure numpy functions, keyword-only parameters, no pydantic.
2. `e2eps_perf.types`: frozen dataclasses for tables and enums (MODCOD table, payload kind, reason codes).
3. Adaptors (later issue): plan and Network State Builder output to arrays.
4. Evaluator and outer components (later issues).

## 3. Modelling

| Module | Content |
|---|---|
| `units` | dB to linear and back, safe against zero and negative infinity |
| `sinr` | C/(N+I) per hop; transparent end-to-end combination (sum of inverses); regenerative per-hop independence and frame-error combination |
| `modcod` | MODCOD table, selection from SINR with implementation loss, spectral efficiency with roll-off, link margin |
| `throughput` | Symbol rate times efficiency, capped by capacity and demand |
| `delay` | Propagation, onboard processing, gateway and core, queueing |
| `availability` | OR over the beam paths of one carrier ID, fault masks, time and regional aggregation |
| `contention` | Capacity split by plan percentage share per member, capped at demand, unused share redistributed |
| `diagnostics` | Reason codes and limiting-hop helpers |

Array convention: shape (..., hops) with the hop axis last; unavailable hops have SINR 0 (no service) and a reason code is reported separately.

## 4. Deployment

No service. The package lives in `libs/e2eps-perf/` and is a path dependency of the root `pyproject.toml`. The Dockerfile copies it before `poetry install`; the `e2eps` image contains it. CI runs lint, mypy and tests for both packages.

## 5. Observability

Diagnostics arrays returned with each result, a named stdlib logger `e2eps_perf` (no handlers configured, debug per call), metrics derived by the Evaluator and Results Publisher.

## 6. Testing

TDD; every `_private` function tested; golden values from Maral and Bousquet formulas; edge cases (zero interference, infinite dB, empty arrays, NaN hops); a performance test on large arrays; coverage at least 80%.

## 7. Status

Implemented in `libs/e2eps-perf/src/e2eps_perf/`: `units`, `sinr`, `modcod`, `throughput`, `delay`, `availability`, `contention` (plan percentage share per member, capped at demand, unused share reused) and `diagnostics` (reason codes, limiting hop, logger `e2eps_perf`). The Evaluator core and plan adaptor followed; the live status of all implementation work is in [e2eps-implementation-status.md](e2eps-implementation-status.md).

## 8. Steps (one commit each)

1. ADR-E2EPS-019, this plan, C4 alignment.
2. Package skeleton and wiring (pyproject, Docker, Make, mypy, ruff, CI), `units`, `types`.
3. `sinr`.
4. `modcod` and margin, throughput.
5. `delay` and capacity.
6. `availability`.
7. `contention` v0.
8. Observability: diagnostics and logging.
9. Documentation, `make e2eps-check`, PR closing #7.
