# Delivery Package: the 30-Minute Talk

A short, simple version of the design for presenting the Digital Twin 2026 challenge (ADR-E2EPS-049). The full model
stays in [`docs/diagrams/`](../diagrams/README.md) for deep questions.

## Contents

| Item | File | Open with |
|---|---|---|
| Presentation, unbranded, 14 slides | [`presentation/e2eps-delivery-2026.html`](presentation/e2eps-delivery-2026.html) | Any browser, offline |
| Diagrams (LikeC4 source) | [`diagrams/`](diagrams/) | `make delivery-c4-preview`, then http://localhost:5174 |
| Diagrams (PNG) | [`diagrams/assets/`](diagrams/assets/) | Any image viewer; refresh with `make delivery-c4-export` |

| Diagram | Shows |
|---|---|
| [`dev_setup`](diagrams/assets/dev_setup.png) | Local development setup: Copilot CLI, context files, agents, memory, MCP servers, GitHub CI, Codex reviewer |
| [`dt_context`](diagrams/assets/dt_context.png) | The Digital Twin: six subsystems and the external systems |
| [`e2eps_modules`](diagrams/assets/e2eps_modules.png) | The modules inside the E2EPS |
| [`workflow_simplified`](diagrams/assets/workflow_simplified.png) | Sequence today: the user plan to KPIs |
| [`workflow_production`](diagrams/assets/workflow_production.png) | Sequence in production: every subsystem connected |
| [`cloud_scaling`](diagrams/assets/cloud_scaling.png) | Proposed cloud deployment and its scaling paths |
| [`cloud_providers`](diagrams/assets/cloud_providers.png) | The same deployment on Azure or AWS: each node names the option of each provider (ADR-E2EPS-051) |

## Legend

- **Green, solid line:** built and running today.
- **Grey, dashed line:** proposed.
- The cloud diagram is all proposed and uses one colour (LikeC4 deployment views do not take the global style).
- Labels give the connection type only: HTTP JSON, REST, queue, SQL, Parquet, in-process, feed or stream.

## Scaling paths

| Path | When | How |
|---|---|---|
| 1 | Today, one study | One process, vectorised numpy over the steps |
| 2 | Long runs or large constellations | Split a run into step blocks on workers autoscaled on queue depth |
| 3 | Plan sweeps | One job per candidate plan, same workers |
| 4 | Dense co-frequency interference | Optional GPU pool, scale to zero when idle |

Vendor-neutral. The `cloud_providers` view maps each node to Azure and AWS (ADR-E2EPS-051):

| Node | Azure | AWS |
|---|---|---|
| Edge and SSO | Front Door, Entra ID | CloudFront, Cognito |
| Control plane | Container Apps | ECS on Fargate |
| Queue | Service Bus | SQS |
| E2EPS workers (paths 2, 3) | Container Apps Jobs (KEDA) | AWS Batch on Fargate |
| GPU pool (path 4) | Container Apps serverless GPU | AWS Batch on EC2 GPU |
| Results database | PostgreSQL Flexible Server | RDS for PostgreSQL |
| History store | Blob Storage | S3 |

## Run sheet (30 minutes)

| # | Slide | Min | Message |
|---|---|---|---|
| 1 | Opening | 1 | The question: will the constellation deliver what we promise? |
| 2 | The question and the scope | 2 | Physics in, KPIs out; packets are out of scope |
| 3 | Digital Twin context | 3 | Six subsystems; green is built, grey is proposed |
| 4 | Inside the E2EPS | 2 | Small pure modules: validate, schedule, position, budget, evaluate, aggregate |
| 5 | Workflow today | 2 | One request, one process, one KPI report |
| 6 | Workflow in production | 2 | Customer needs feed the planner (Service Demand & SLA); same engine, orchestration grows around it |
| 7 | Two modules, I/O | 3 | Reject early, then compute fast |
| 8-9 | Demo: plan view and KPIs | 7 | Live: load the Caribbean cruise, validate, view, run (screenshots as backup) |
| 10 | Cloud and scaling | 2 | Scale only when the study needs it: paths 1 to 4 |
| 11 | Azure or AWS | 1 | Same shape on either provider; only managed services change |
| 12 | Development setup | 2 | One developer, an AI agent, CI and an independent reviewer |
| 13 | Assumptions, questions, next steps | 2 | What to confirm, what to build next |
| 14 | Closing and questions | 1 + Q&A | Simple today, ready to grow |

Tips:
- Start the demo before the talk with `scripts/local-deploy.sh --skip-install` (Linux) or
  `scripts\local-deploy.cmd -SkipInstall` (Windows).
- Open wide sequence diagrams full screen with the expand button on the slide.
- Keep the full C4 model and the old deck ([`docs/presentation/`](../presentation/README.md)) open in another tab for
  deep questions.

## Rebuild the presentation

The deck is built with the manual pack pipeline of ADR-E2EPS-047, from the PNGs in `diagrams/assets/`, three short
cards and two app screenshots. Export the diagrams first with `make delivery-c4-export`.
