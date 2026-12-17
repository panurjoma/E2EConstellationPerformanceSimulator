# arc42: E2EPS

Living architecture document of the E2EPS (one per system). Fill in the sections relevant to the current design; skip the rest.

| # | Section | Status |
|---|---|---|
| 1 | Introduction and Goals | See [README](../../../README.md); KPIs: capacity, user throughput, availability, latency |
| 2 | Constraints | Python; high-complexity spatial/physics computation; no packet-level modelling |
| 3 | Context and Scope | C4 `index` and `dt_context`: engineers, the Digital Twin and 7 external systems (Flight Dynamics, Weather, Spectrum DB, Network Management, Production Telemetry, Identity, AI provider); formats in the [ICD register](../ICD/README.md) |
| 4 | Solution Strategy | Split by segment; shared pure libraries; hybrid integration; simulation first (ADR-E2EPS-005..008). Six subsystems around a shared Study Contract; vectorised pure functions over steps, scaled out by step blocks in the target (ADR-E2EPS-043, 045) |
| 5 | Building Block View | C4 `dt_subsystems`, `dt_containers(_implemented)`, `e2eps_components(_implemented)`; SysML BDD and IBD (ADR-E2EPS-044); status and module I/O in TDD 2.0 and 4.1 |
| 6 | Runtime View | Implemented: `e2eps_run_implemented`, `uc_build_study`, `uc_validate_plan_view`, `uc_run_kpis`, SysML run activity. Target: `e2eps_run_target`, `mode_a_design_validation`, `mode_b_plan_sweep`, `twin_vs_real` |
| 7 | Deployment View | `deployment_local` (implemented: uvicorn, Vite, Copilot runtime, CI), `deployment_cloud_target` (vendor-neutral) and `deployment_azure_example` (ADR-E2EPS-011, 045); `dev_setup_view` |
| 8 | Crosscutting Concepts | Study Contract shared by all subsystems (JSON Schema with `schema_version` in the target); implemented/partial/target status on every element; run provenance record; OpenTelemetry observability; OIDC roles and team quotas (ADR-E2EPS-045) |
| 9 | Architecture Decisions | [ADR index](../ADR/README.md) |
| 10 | Quality Requirements | Performance: numpy vectorisation over steps, step blocks on parallel workers for large runs. Reproducibility: provenance (study, schema, code, ephemeris, profile and weather versions, seed). Correctness: hard constraints reject plans before the run; tests with an 80% coverage gate |
| 11 | Risks and Technical Debt | Fixed propagation (no ITU-R rain or gases); interference only as plan dB deltas; no SLA verdict; circular Keplerian orbits; sequential single-host run; demo API without authentication. Priorities P1 to P3 in ADR-E2EPS-043 |
| 12 | Glossary | See below |

## Glossary

| Term | Meaning |
|---|---|
| Scenario | Versioned definition of a design (constellation, link types, terminals, gateways), demand, SLA targets, faults and run parameters |
| Plan (mission plan) | Time-tagged assignments: for each terminal and time, which beam (of which design) each carrier signal uses, the terminals it serves and the ordered ground and space nodes it traverses, plus frequency and power. Reconfiguration is assumed seamless (ADR-E2EPS-015) |
| Run | One E2EPS evaluation of a scenario with one plan |
| Study | A set of runs launched by the Orchestrator in mode A (design validation) or mode B (plan sweep) |
| SLA target | Per terminal class availability, throughput and latency the design must meet |
| Carrier ID | Stable identifier of a carrier signal in the plan. One carrier ID may be assigned to several overlapping beams for outage protection (ADR-E2EPS-015) |
| Transparent / regenerative payload | Satellite amplifies and translates the signal, carrying noise forward, or demodulates and remodulates it; end-to-end SINR combines differently (ADR-E2EPS-017) |
| Hard constraint | Validity rule for a plan (spectrum, capability, payload, power, regulatory, structure). Checked before and during the run; see ADR-E2EPS-014 |
| Soft metric | Delay, throughput, availability or capacity: a KPI against the SLA target, never a validity condition |
| Emulator profile | Delay, loss and jitter parameters per link type and segment; set in the Frontend today, calibrated from production telemetry in the future (ADR-E2EPS-010) |
| Execution mode | Simulation (discrete time step) or emulation (real-time), see ADR-E2EPS-007 |
