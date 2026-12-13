# ADR-E2EPS-013: E2EPS Compute and Caching Strategy

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

A study evaluates many independent time steps, and mode B repeats that for N candidate plans. Orbit propagation, visibility, geometry and link budgets are array-heavy. Much of the work is identical across plans and studies (ADR-E2EPS-012 makes steps stateless and independent).

## Decision

- **Parallelism first.** Scale by running independent steps and plans in parallel on CPU batch workers (ADR-E2EPS-011). This is the default.
- **Vectorised kernels.** Orbit propagation, visibility, geometry and link budgets are written as pure array functions (numpy first), so a step batch is computed in one call.
- **Optional GPU worker pool (design-only).** The same kernels can run on a GPU array backend (for example CuPy or JAX) behind a thin backend switch. Used only for large constellations or step counts. Not implemented.
- **Content-addressed stage cache.** Each reusable stage output is keyed by a hash of its inputs (constellation design, positions input, time window and step, link configuration, model version) and reused on a hit.
  - Orbit and visibility outputs depend only on constellation and time, so they are shared across all plans and studies.
  - Geometry and link budgets depend on those plus terminal, gateway and link configuration.
  - Plan-dependent stages (path resolution, performance, SLA) always recompute.
  - Stochastic impairments are keyed by seed and step index.
  - Cache keys include model and library versions, and emulator profile versions.
- **Granularity.** The cache key is per carrier hop (carrier, asset, step inputs, power allocated at the asset), so a result already computed for that carrier and asset is never recomputed (ADR-E2EPS-016).
- **Storage tiers.** Hot: in-process memory and Redis. Warm: chunked columnar files (Parquet or Zarr) in the Data Store. Cached stage outputs are never the source of truth; results and provenance are.
- **Multi-fidelity pruning for mode B (design-only).** A cheap, coarse evaluation (coarser time step, simplified link model) prunes weak candidate plans, and the exact E2EPS runs on the top K. Pruning results are labelled as approximate.
- **Adaptive time stepping (design-only).** Fine steps around handovers and events, coarse otherwise.

## Consequences

- A plan sweep pays for orbit, visibility and geometry once, not N times.
- Cache invalidation depends on complete keys; a missing input in the key gives silently stale results, so key construction needs tests.
- GPU support adds a backend abstraction that is only exercised if the GPU pool is built.

## Alternatives Not Selected

- GPU as the default: the work is mostly parallel at step and plan level, so CPU workers scale simply and cheaply.
- No caching: simple, but a mode B sweep repeats identical orbit and geometry work.
- Distributing a single run across machines: not needed while steps are independent.

## Traceability

ADR-E2EPS-011, 012; C4 `e2eps_components`, `deployment_cloud_target`, `deployment_azure_example`; issue #5.
