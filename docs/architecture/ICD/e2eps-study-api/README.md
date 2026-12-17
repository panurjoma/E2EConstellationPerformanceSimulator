# ICD: E2EPS Study API

Interface between the Workbench frontend (and any client, such as the Scenario Generator) and the E2EPS: validate a
study, build its plan view, run it, and talk to the scenario assistant. Implemented as the local demo API
(ADR-E2EPS-035, 042). In the target the same contract sits behind the API Gateway and the Orchestrator
(ADR-E2EPS-045).

| Field | Value |
|---|---|
| Provider | E2EPS API, `src/e2eps/api/app.py` (FastAPI) |
| Consumers | Frontend (`frontend/src/api`), scripts, Scenario Generator |
| Transport | HTTP+JSON; NDJSON stream for `/assistant/stream` |
| Contract | [`ICD.md`](ICD.md), OpenAPI 3.1 in [`http/openapi.json`](http/openapi.json) |
| Version | API version = E2EPS package version (`0.1.0`) |
| Status | Implemented (local, no authentication) |

Regenerate the OpenAPI after changing the API or the Study Contract models:

```bash
make e2eps-openapi
```
