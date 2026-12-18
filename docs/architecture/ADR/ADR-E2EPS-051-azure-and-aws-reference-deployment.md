# ADR-E2EPS-051: Azure and AWS Reference Mapping for the Cloud Deployment

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-18 |
| Author | Pablo Hinojosa |

## Context

The cloud deployment in the delivery package (`cloud_scaling`, ADR-E2EPS-049) is vendor-neutral. The audience asks
what this means in practice on the two most common providers. The design must not depend on either one.

## Decision

- Add the delivery view `cloud_providers`. It has the same nodes, components, connections and scaling paths as
  `cloud_scaling`, and each node title names the Azure option and then the AWS option. It is a separate deployment
  environment, `providers`.
- Reference mapping:

| Node | Azure | AWS |
|---|---|---|
| Edge and SSO | Front Door, Entra ID | CloudFront, Cognito |
| Control plane (API, assistant, orchestrator, Planning) | Container Apps | ECS on Fargate |
| Queue | Service Bus | SQS |
| E2EPS workers, paths 2 and 3, autoscaled on queue depth | Container Apps Jobs (KEDA queue scaler) | AWS Batch on Fargate |
| GPU pool, path 4, scale to zero | Container Apps serverless GPU | AWS Batch on EC2 GPU instances |
| Results database | Azure Database for PostgreSQL Flexible Server | Amazon RDS for PostgreSQL |
| History store (Parquet) | Blob Storage | S3 |

- Only managed container, queue, PostgreSQL and object-storage services are used. Kubernetes (AKS, EKS) stays an
  option for later, when many services must share one cluster.

## Consequences

- The deployment can move between providers: the images, the job and queue contract, the PostgreSQL schema and the
  Parquet layout do not change.
- Each provider needs its own adapters: the queue client (Service Bus or SQS), object storage (Blob or S3) and
  identity (Entra ID or Cognito). They sit behind ports, like the AI provider today.
- Provider choice, region and cost estimates are still open for Engineering.

## Alternatives Not Selected

- One diagram per provider: twice the slides for the same shape; the differences fit in the node titles.
- Kubernetes on both (AKS, EKS): one runtime on both, but more to operate than a small team needs at first.

## Traceability

- ADR-E2EPS-045 (target interfaces and scaling paths), ADR-E2EPS-049 (delivery package), ADR-E2EPS-050 (Service
  Demand & SLA module, part of the control plane).
