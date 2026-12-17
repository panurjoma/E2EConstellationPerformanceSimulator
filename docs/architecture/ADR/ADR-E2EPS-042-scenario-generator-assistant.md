# ADR-E2EPS-042: Scenario generator assistant in the Study builder

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-17 |
| Author | Pablo Hinojosa |

## Context

Issue #25 asks for an assistant in the Study builder. The user types a request ("add a gateway in Madrid and route
carrier c2 through it"), an AI agent drafts the study in the format the API already accepts, and the user loads the
result into the builder. The user chose GitHub Copilot as the agent. Every request should use the same session,
opened in this repository so the agent can read the scenario and plan formats. The default model is Sonnet
(`claude-sonnet-5.5`). The Scenario Generator component (#9) was closed without implementation, so this is
the first generator the demo has. It must not turn the E2EPS into a chat product: it stays a thin front end to the
same `/validate` logic.

## Decision

- **Agent behind the API.** `src/e2eps/assistant/` holds pure functions (prompt building, proposal extraction,
  study parsing and validation) and an `AssistantAgent` port (`ask`, `reset`, `close`). `CopilotAssistantAgent` is the
  only module that imports the Copilot Python SDK (`github-copilot-sdk` 1.0.35), and it imports it lazily.
- **One persistent session.** The session id is fixed (`e2eps-scenario-assistant`) and the working directory is the
  repository root. The session is resumed when it exists, so the conversation survives API restarts. **New
  conversation** deletes it and opens a fresh one. One lock serialises turns.
- **Least privilege.** The session can only use the built-in read-only tools `view`, `grep` and `glob`, plus a custom
  `validate_study` tool that runs the Constraint Validator (ADR-E2EPS-033) on a proposed study. The system message
  points the agent at `src/e2eps/scenario/models.py`, `src/e2eps/plan/models.py` and the bundled examples. It tells
  the agent to validate before proposing, and to emit the full study in one fenced ```` ```e2eps-study ```` JSON
  block.
- **Endpoints.** `POST /assistant` takes `{message, draft?}`, where the draft is raw JSON because a builder draft may
  not parse yet. It returns `{reply, proposal, validation, errors}`, and the backend validates the proposal again
  instead of trusting the agent. `POST /assistant/reset` starts a new conversation. Both answer 503 when the agent
  is unavailable: SDK not installed, not signed in, or a runtime failure.
- **Optional dependency.** The SDK lives in the optional Poetry group `assistant`, installed with
  `make e2eps-install-assistant`. CI and the Docker images do not install it. pydantic moves from 2.5.3 to 2.11.10,
  which the SDK requires.
- **Bundled runtime.** The adapter starts the runtime bundled with the SDK. It removes the environment variables of
  a parent Copilot CLI (`COPILOT_CLI_PATH` and similar), whose newer protocol the SDK may not speak.
- **Configuration.** `E2EPS_ASSISTANT_MODEL` overrides the model, and `E2EPS_ASSISTANT_WORKDIR` overrides the
  working directory.
- **Frontend.** An assistant panel in the Study builder shows a message box, the conversation, a busy state, error
  turns and a summary of the proposal (valid, valid with warnings, rejected, or does not parse).
  - **Load into builder** sets the draft while keeping the reference, so the draft shows as edited and **Reset**
    still works; when no reference is loaded, the proposal becomes the reference.
  - **New conversation** resets the session.

## Consequences

- Users can describe a study in plain language and get a validated draft. They keep full control: nothing is
  applied until they load and then apply it.
- The agent cannot write files or run commands, and the backend validates every proposal again.
- Tests use a fake agent and a fake SDK, so CI needs neither the SDK nor Copilot access.
- The agent re-emits the whole study. A large study takes about 2 minutes per turn (the 24-satellite example), and
  each turn costs tokens. A JSON patch proposal would be faster (future improvement).
- The SDK is in technical preview. A protocol change in the bundled runtime, or a new event type, can need an SDK
  bump. On session shutdown, SDK 1.0.35 logs a harmless `'destroy' is not a valid ShutdownType` callback error.
- The persistent session is shared by every browser tab using the same API process, which suits the single-user demo.

## Alternatives Not Selected

- **Agent in the browser** (TypeScript SDK): it would need Copilot credentials in the browser and would skip the
  backend validation.
- **A new session per request**: the user asked for one continuous conversation.
- **Full agent tools (edit, shell)**: not needed to draft a study, and riskier.
- **The SDK in the main dependencies**: every install and CI run would need the Copilot runtime.

## Traceability

- Issue #25; ADR-E2EPS-033 (validator), 035 (API), 036 (frontend), 041 (Study builder).
- TDD sections 3, 4, 6, 9, 10 and 12.
- Code: `src/e2eps/assistant/`, `src/e2eps/api/app.py`, `frontend/src/components/builder/AssistantPanel.tsx`,
  `frontend/src/builder/assistant.ts`.
