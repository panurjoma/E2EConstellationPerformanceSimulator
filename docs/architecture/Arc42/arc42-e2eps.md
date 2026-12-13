# arc42: E2EPS

Living architecture document of the E2EPS (one per system). Fill in the sections relevant to the current design; skip the rest.

| # | Section | Status |
|---|---|---|
| 1 | Introduction and Goals | See [README](../../../README.md); KPIs: capacity, user throughput, availability, latency |
| 2 | Constraints | Python; high-complexity spatial/physics computation; no packet-level modelling |
| 3 | Context and Scope | C4 L1 view `e2eps_context` (Digital Twin and its users) |
| 4 | Solution Strategy | Split by segment; shared pure libraries (RF/Link, Path); hybrid integration; simulation first (ADR-E2EPS-005..008) |
| 5 | Building Block View | C4 L2 views `digital_twin_containers`, `platform_flow`, `model_flow`; component table in TDD 2.1 |
| 6 | Runtime View | C4 dynamic view `mode_a_design_validation`, `mode_b_plan_sweep` |
| 7 | Deployment View | Local Docker Compose (ADR-E2EPS-003); cloud target view `deployment_cloud_target` (ADR-E2EPS-011) |
| 8 | Crosscutting Concepts | TBD |
| 9 | Architecture Decisions | [ADR index](../ADR/README.md) |
| 10 | Quality Requirements | TBD |
| 11 | Risks and Technical Debt | TBD |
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
