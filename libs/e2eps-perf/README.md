# e2eps-perf

Pure, stateless, numpy-only performance primitives used by the E2EPS Performance & SLA Evaluator.
See ADR-E2EPS-019 and `docs/architecture/TDD/e2eps-perf-library-implementation-plan.md`.

- No pydantic, no domain models and no I/O: inputs and outputs are numpy arrays.
- Logging uses the named logger `e2eps_perf`; no handlers are configured here.
