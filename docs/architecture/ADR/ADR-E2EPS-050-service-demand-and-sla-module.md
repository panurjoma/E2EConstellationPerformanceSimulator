# ADR-E2EPS-050: Service Demand & SLA Module in the Planning Subsystem

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-18 |
| Author | Pablo Hinojosa |

## Context

No module of the Digital Twin owns what a customer asks for:
- the Scenario & Config Manager stores demand and SLA targets as plain study inputs (ADR-E2EPS-005);
- the Mission Planner reads them to generate candidate plans;
- the E2EPS uses the SLA targets per terminal class only to score KPIs.

The planner needs a clear, versioned statement of customer needs to adjust plans to the demand. These needs are:
- SLA targets: committed and peak throughput, availability, latency;
- the terminals to use;
- the area to serve. For a mobile terminal, the area is a route or a service area.

The six subsystems of the context view should stay six (ADR-E2EPS-049).

## Decision

- Add a small target module, **Service Demand & SLA**, to the **Planning** subsystem, upstream of the Mission
  Planner (Plan Generator in the delivery model).
- It captures customer service requests and keeps them as versioned **demand sets**. Each request records:
  - the customer and the service;
  - SLA targets: committed and peak throughput, availability, one-way latency;
  - terminal types and counts;
  - the area to serve: a fixed site, a region polygon, or a route and time window for mobile terminals.
- Interfaces (all target):
  - API Gateway to Service Demand: REST, to create and version demand sets. The form lives in the Workbench.
  - Mission Planner to Service Demand: an in-process call inside Planning. The planner reads the demand set and the
    SLA targets to plan against.
  - Service Demand to the Scenario & Config Manager: REST. It writes the SLA targets and terminals into the study,
    so the E2EPS KPIs carry an SLA verdict. Storage is the Data Platform, through the Scenario & Plan Repository.
- The production workflow becomes:
  1. The engineer enters the customer needs.
  2. The API saves the demand set.
  3. The orchestrator asks the Plan Generator for candidate plans.
  4. The Plan Generator reads the demand set.
  5. Runs are queued to the E2EPS, as before.
- Applied to the delivery model (`dt_context`, `workflow_production`, `cloud_scaling`) and to the full C4 model:
  - the container `planning.service_demand`;
  - the relations above;
  - the Mode B dynamic view.

## Consequences

- Customer needs have one owner and one versioned format. The planner, the E2EPS and the dashboards read the same SLA
  targets.
- Planning now holds both what the customer asks for and how it is served. They stay separate modules, so either can
  move out later.
- The Demand & Traffic Emulator (Emulation) still produces traffic profiles. Service Demand states the contract;
  the emulator models how traffic behaves.
- Nothing changes in the implemented code. Today SLA targets per terminal class stay in the scenario.

## Alternatives Not Selected

- In Workbench & Platform, next to the study editor: the platform would own business data that the planner depends
  on, across subsystems.
- A seventh subsystem, Customer & Service Management: cleanest ownership, but it adds a subsystem for one small
  module and breaks the six-subsystem context used in the talk.

## Traceability

- Challenge brief: capacity, throughput, availability and latency against customer needs.
- ADR-E2EPS-005 (component inventory), 015 (path library), 043 (architecture refresh), 045 (interfaces), 049
  (delivery package).
