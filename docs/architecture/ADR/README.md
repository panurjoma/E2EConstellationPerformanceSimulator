# Architecture Decision Records

ADRs use Michael Nygard's format. Copy [`ADR-TEMPLATE.md`](ADR-TEMPLATE.md) to `ADR-E2EPS-NNN-short-slug.md`.

| ADR | Status | Topic |
|---|---|---|
| [ADR-E2EPS-001](ADR-E2EPS-001-likec4-for-architecture-diagrams.md) | Accepted | LikeC4 for C4 diagrams, served through Docker |
| [ADR-E2EPS-002](ADR-E2EPS-002-python-toolchain-and-quality-gates.md) | Accepted | Python toolchain and quality gates aligned with ARC |
| [ADR-E2EPS-003](ADR-E2EPS-003-local-deployment-and-github-actions-ci.md) | Accepted | Local-only deployment with GitHub Actions CI |
| [ADR-E2EPS-004](ADR-E2EPS-004-documentation-standards.md) | Accepted | Documentation standards from SCoE SOPs |
| [ADR-E2EPS-005](ADR-E2EPS-005-digital-twin-component-decomposition.md) | Accepted, amended by 043 | Digital Twin component decomposition |
| [ADR-E2EPS-006](ADR-E2EPS-006-hybrid-integration-style.md) | Accepted, partly superseded by 045 | Hybrid integration style per interface |
| [ADR-E2EPS-007](ADR-E2EPS-007-simulation-vs-emulation-split.md) | Accepted | Simulation and emulation split |
| [ADR-E2EPS-008](ADR-E2EPS-008-study-modes-and-mission-planner.md) | Accepted | Study modes and Mission Planner |
| [ADR-E2EPS-009](ADR-E2EPS-009-emulators-as-per-link-feeds.md) | Accepted | Emulators as per-link impairment and demand feeds |
| [ADR-E2EPS-010](ADR-E2EPS-010-emulator-configuration-and-calibration.md) | Accepted | Emulator configuration and calibration |
| [ADR-E2EPS-023](ADR-E2EPS-023-per-terminal-evaluation-and-airtime-contention.md) | Accepted | Per-terminal evaluation and airtime contention |
| [ADR-E2EPS-024](ADR-E2EPS-024-per-node-packet-loss.md) | Accepted | Per-node packet loss |
| [ADR-E2EPS-025](ADR-E2EPS-025-scenario-catalogue-node-subtypes-and-link-technology.md) | Accepted | Scenario catalogue, node subtypes and link technology per hop |
| [ADR-E2EPS-026](ADR-E2EPS-026-position-provider-wgs84-circular-orbits.md) | Accepted | Position provider: WGS-84, unperturbed circular orbits and dead reckoning |
| [ADR-E2EPS-030](ADR-E2EPS-030-asset-utilisation.md) | Accepted | Asset utilisation KPIs |
| [ADR-E2EPS-031](ADR-E2EPS-031-end-to-end-pipeline-and-cli.md) | Accepted | End-to-end pipeline entry point and CLI |
| [ADR-E2EPS-032](ADR-E2EPS-032-in-process-orbit-model-for-the-demo.md) | Accepted, target partly superseded by 045 | In-process Orbit Model for the demo |
| [ADR-E2EPS-033](ADR-E2EPS-033-simple-constraint-validator.md) | Accepted | Simple Constraint Validator |
| [ADR-E2EPS-034](ADR-E2EPS-034-delta-only-interference-by-default.md) | Accepted | Plan interference deltas only, by default |
| [ADR-E2EPS-035](ADR-E2EPS-035-local-fastapi-api-for-the-demo.md) | Accepted | Local FastAPI API of the E2EPS for the demo frontend |
| [ADR-E2EPS-037](ADR-E2EPS-037-3d-constellation-plan-view.md) | Accepted | 3D constellation plan view, beam types and panel tabs |
| [ADR-E2EPS-038](ADR-E2EPS-038-kpi-dashboards-and-shared-session.md) | Accepted | KPI dashboards tab and shared study session |
| [ADR-E2EPS-039](ADR-E2EPS-039-optical-link-capacity-sharing.md) | Accepted | Optical link capacity sharing and terminal count |
| [ADR-E2EPS-041](ADR-E2EPS-041-study-builder-tab.md) | Accepted | Study builder tab |
| [ADR-E2EPS-052](ADR-E2EPS-052-submission-package-layout-and-session-report.md) | Accepted | Submission package layout and Copilot session report |
| [ADR-E2EPS-051](ADR-E2EPS-051-azure-and-aws-reference-deployment.md) | Accepted | Azure and AWS reference mapping for the cloud deployment |
| [ADR-E2EPS-050](ADR-E2EPS-050-service-demand-and-sla-module.md) | Accepted | Service Demand & SLA module in the Planning subsystem |
| [ADR-E2EPS-049](ADR-E2EPS-049-simplified-delivery-package.md) | Accepted | Simplified delivery package for the 30-minute talk |
| [ADR-E2EPS-048](ADR-E2EPS-048-local-deployment-scripts.md) | Accepted | One-command local deployment scripts for Linux and Windows |
| [ADR-E2EPS-047](ADR-E2EPS-047-challenge-presentation-single-html.md) | Accepted | Challenge presentation as a single-file HTML deck |
| [ADR-E2EPS-046](ADR-E2EPS-046-development-workflow-record-and-submission-package.md) | Accepted | Development workflow record and submission package |
| [ADR-E2EPS-045](ADR-E2EPS-045-target-interfaces-and-technologies.md) | Accepted | Target interfaces and technologies of the Digital Twin |
| [ADR-E2EPS-044](ADR-E2EPS-044-sysml-views-in-plantuml.md) | Accepted | SysML views of the E2EPS in PlantUML |
| [ADR-E2EPS-043](ADR-E2EPS-043-digital-twin-architecture-refresh.md) | Accepted | Digital Twin architecture refresh with implementation status |
| [ADR-E2EPS-042](ADR-E2EPS-042-scenario-generator-assistant.md) | Accepted | Scenario generator assistant in the Study builder |
| [ADR-E2EPS-040](ADR-E2EPS-040-single-path-per-terminal.md) | Accepted | Single path per terminal per plan entry |
| [ADR-E2EPS-036](ADR-E2EPS-036-demo-frontend-structure.md) | Accepted | Demo frontend structure and the plan view tab |
| [ADR-E2EPS-029](ADR-E2EPS-029-kpi-aggregation.md) | Accepted | KPI aggregation |
| [ADR-E2EPS-028](ADR-E2EPS-028-plan-interference-deltas-per-node-side.md) | Accepted | Plan interference deltas per node side |
| [ADR-E2EPS-027](ADR-E2EPS-027-network-state-builder-and-link-budget.md) | Accepted | Network State Builder and link budget |
| [ADR-E2EPS-022](ADR-E2EPS-022-endpoint-kinds-signal-flow-paths-and-hop-power.md) | Accepted | Endpoint kinds, signal-flow paths and per-hop transmit power |
| [ADR-E2EPS-021](ADR-E2EPS-021-plan-schema-v1-and-step-scheduling.md) | Accepted, amended by 022 | Plan schema v1 and step scheduling adaptor |
| [ADR-E2EPS-020](ADR-E2EPS-020-demo-frontend-scenario-generator-and-results-publisher.md) | Accepted | Demo frontend, AI-assisted scenario generator and Results Publisher scope |
| [ADR-E2EPS-019](ADR-E2EPS-019-perf-library-separate-package.md) | Accepted | Performance library as a separate package |
| [ADR-E2EPS-018](ADR-E2EPS-018-clock-contract-and-fault-schema.md) | Accepted | Clock contract and fault schema |
| [ADR-E2EPS-017](ADR-E2EPS-017-interference-evaluation-and-payload-type.md) | Accepted | Interference evaluation and payload-type combination rules |
| [ADR-E2EPS-016](ADR-E2EPS-016-computation-pipeline-and-coupling-assumption.md) | Accepted | E2EPS computation pipeline, computation catalogue and coupling assumption |
| [ADR-E2EPS-015](ADR-E2EPS-015-plan-model-carrier-beam-assignment.md) | Accepted | Plan model, shared channels and seamless reconfiguration |
| [ADR-E2EPS-014](ADR-E2EPS-014-hard-constraints-and-plan-validation.md) | Accepted | Hard constraints, plan validation tiers and violation observability |
| [ADR-E2EPS-013](ADR-E2EPS-013-compute-and-caching-strategy.md) | Accepted | E2EPS compute and caching strategy |
| [ADR-E2EPS-012](ADR-E2EPS-012-e2eps-internal-decomposition-and-stateless-steps.md) | Accepted | E2EPS internal decomposition and stateless time-step execution |
| [ADR-E2EPS-011](ADR-E2EPS-011-local-and-cloud-target-deployment.md) | Accepted | Local implemented deployment and vendor-neutral cloud target |
