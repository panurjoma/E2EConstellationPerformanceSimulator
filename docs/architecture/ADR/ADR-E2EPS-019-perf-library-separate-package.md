# ADR-E2EPS-019: Performance Library as a Separate Package

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-14 |
| Author | Pablo Hinojosa |

## Context

The Performance Primitives Library (`perf_library`, ADR-E2EPS-012) is the innermost E2EPS component. ADR-E2EPS-016 and 017 define what it must compute. Implementation starts from the inner components so that outer components (Evaluator, adaptors) can be built on a tested, reusable core. Issue #7.

## Decision

- **Scope.** The library holds the pure formulas: dB and linear conversions, C/(N+I) and transparent or regenerative combination (ADR-E2EPS-017), MODCOD selection with roll-off and implementation loss, link margin, throughput and capacity, delay, availability (OR over the beam paths of a carrier ID), and a simple shared-channel contention model (v0). The Performance & SLA Evaluator becomes a thin orchestrator and adaptor around it.
- **Packaging.** A separate Poetry package `e2eps-perf` (import name `e2eps_perf`) in `libs/e2eps-perf/`, with its own `pyproject.toml` and tests, consumed by the E2EPS root package as a path dependency. It depends only on numpy. It is part of the E2EPS and ships in the `e2eps` image; it has no service of its own.
- **API.** Numpy arrays only, shaped (steps, carriers, hops) or a documented subset, with keyword-only parameters for functions with more than 2-3 parameters. No pydantic and no domain models inside the library; conversion lives in adaptors at the edge.
- **Contention.** Each member of a shared resource (terminal on a carrier, carrier on a channel) has a percentage share in the plan. A member gets at most its demand; capacity it does not use is redistributed to the others in proportion to their shares (assumption A6, ADR-E2EPS-020).
- **Observability.** Functions return diagnostics arrays next to the results (limiting hop, margin, chosen MODCOD index, unavailable reason code). The library also logs through a named stdlib logger (`e2eps_perf`) without configuring handlers, so the host decides the output. Metrics are derived by the Evaluator and Results Publisher.
- **Quality.** Same gates as the root package (ruff, mypy, 80% coverage), private functions tested, golden values from textbook link-budget formulas.

## Alternatives considered

- Subpackage `e2eps.perf` inside the root package: simpler, but less reusable and mixes library and service code.
- Scalar convenience wrappers: rejected to keep one vectorised code path (performance, ADR-E2EPS-013).

## Consequences

- Separate packaging adds wiring: path dependency in the root `pyproject.toml`, Dockerfile copy order, Make, mypy and ruff paths, CI coverage of both packages.
- The library can later be extracted or published with no change to its API.
- Logging inside a hot numeric library must stay at debug level or per call, never per element.
