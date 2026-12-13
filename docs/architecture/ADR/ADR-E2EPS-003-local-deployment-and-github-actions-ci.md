# ADR-E2EPS-003: Local-Only Deployment with GitHub Actions CI

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-13 |
| Author | Pablo Hinojosa |

## Context

ARC deploys services to Kubernetes with Helm through Azure DevOps pipelines. The E2EPS challenge is delivered as source and an executable run locally, and lives on GitHub.

## Decision

- Deployment is local only, through Docker Compose (`docker/docker-compose.yaml`). No Kubernetes, Helm, Key Vault or Azure Library variables.
- ARC's Azure DevOps pipeline stages are adapted to GitHub Actions: lint, mypy, tests with coverage, Docker image build, LikeC4 validate/build. Release, Helm, ACR push, Sonar and PR-trigger path checks are not adopted.
- The PR template keeps ARC's testing and documentation questions and drops the Helm/Azure items.

## Consequences

| Benefit | Cost |
|---|---|
| Simple, reproducible local execution | No cluster deployment path; a future one needs a new ADR |
| CI mirrors the local make targets | Sonar quality gate not available |

## Update

ADR-E2EPS-011 adds a vendor-neutral cloud target view. This ADR still governs what is implemented.

## Traceability

`.github/workflows/`, `docker/`, `.github/pull_request_template.md`. TDD section 9.
