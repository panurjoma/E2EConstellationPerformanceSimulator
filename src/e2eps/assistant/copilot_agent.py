"""Copilot SDK adapter of the assistant agent port; the only module that imports the optional SDK.

The agent keeps one session with a fixed id, opened in the repository, so the same conversation resumes across
requests and API restarts. It may only read the repository (view, grep, glob) and call ``validate_study``.
"""

import asyncio
import importlib
import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from e2eps.assistant.agent import AssistantUnavailableError
from e2eps.assistant.models import ProgressSink
from e2eps.assistant.progress import progress_from_event
from e2eps.assistant.prompt import SYSTEM_MESSAGE
from e2eps.assistant.study_check import validation_tool_result

DEFAULT_MODEL = "claude-sonnet-5.5"
SESSION_ID = "e2eps-scenario-assistant"
READ_ONLY_TOOLS = ("view", "grep", "glob")
VALIDATE_TOOL = "validate_study"
MODEL_ENV = "E2EPS_ASSISTANT_MODEL"
WORKDIR_ENV = "E2EPS_ASSISTANT_WORKDIR"
# Set by a parent Copilot CLI (for example when the API is started from its shell); they would pin the runtime of that
# CLI, whose protocol may not match the SDK, instead of the runtime bundled with the SDK.
PARENT_CLI_VARIABLES = frozenset(
    {"COPILOT_CLI", "COPILOT_CLI_PATH", "COPILOT_CLI_BINARY_VERSION", "COPILOT_CLI_RESOLVED_DIST_DIR"}
    | {"COPILOT_AGENT_SESSION_ID", "COPILOT_LOADER_PID", "COPILOT_DEBUG_NONCE"}
)
INSTALL_HINT = "install it with `make e2eps-install-assistant` (poetry install --with assistant)"


@dataclass(frozen=True)
class AssistantSettings:
    model: str
    working_directory: str
    session_id: str = SESSION_ID
    timeout_s: float = 300.0


@dataclass(frozen=True)
class Sdk:
    """The SDK entry points the adapter uses, so tests can pass a fake."""

    client_type: Callable[..., Any]
    approve_all: Callable[..., Any]
    define_tool: Callable[..., Any]


class ValidateStudyParams(BaseModel):
    study: dict[str, Any] = Field(description="Complete study object with the keys scenario, plan and time_base")


def default_working_directory(module_file: str = __file__) -> str:
    """Repository root when running from a checkout (``src/e2eps/assistant``), otherwise the current directory."""
    root = Path(module_file).resolve().parents[3]
    return str(root) if (root / "pyproject.toml").is_file() else os.getcwd()


def settings_from_env(env: Mapping[str, str], *, default_directory: str) -> AssistantSettings:
    return AssistantSettings(
        model=env.get(MODEL_ENV) or DEFAULT_MODEL,
        working_directory=env.get(WORKDIR_ENV) or default_directory,
    )


def runtime_env(env: Mapping[str, str]) -> dict[str, str]:
    """``env`` without the variables of a parent Copilot CLI, so the SDK starts its own bundled runtime."""
    return {name: value for name, value in env.items() if name not in PARENT_CLI_VARIABLES}


def load_sdk() -> Sdk:
    try:
        copilot = importlib.import_module("copilot")
        tools = importlib.import_module("copilot.tools")
    except ImportError as error:
        raise AssistantUnavailableError(f"Copilot SDK not installed: {INSTALL_HINT}") from error
    return Sdk(
        client_type=copilot.CopilotClient,
        approve_all=copilot.PermissionHandler.approve_all,
        define_tool=tools.define_tool,
    )


def _validate_study(params: ValidateStudyParams) -> str:
    return validation_tool_result(params.study)


def _session_options(sdk: Sdk, settings: AssistantSettings) -> dict[str, Any]:
    validate = sdk.define_tool(
        VALIDATE_TOOL,
        description="Validate a study with the E2EPS Constraint Validator; returns parse errors or the report.",
        params_type=ValidateStudyParams,
        handler=_validate_study,
        skip_permission=True,
    )
    return {
        "on_permission_request": sdk.approve_all,
        "model": settings.model,
        "tools": [validate],
        "available_tools": [*READ_ONLY_TOOLS, VALIDATE_TOOL],
        "system_message": {"mode": "append", "content": SYSTEM_MESSAGE},
        "working_directory": settings.working_directory,
        "streaming": True,
    }


def _event_type(event: Any) -> str:
    kind = getattr(event, "type", "")
    return str(getattr(kind, "value", kind))


def _progress_handler(sink: ProgressSink, *, loop: asyncio.AbstractEventLoop, root: str) -> Callable[[Any], None]:
    """Session event handler that forwards each displayable step to ``sink`` on ``loop`` (the SDK may call it from
    another thread)."""

    def handle(event: Any) -> None:
        progress = progress_from_event(event_type=_event_type(event), data=getattr(event, "data", None), root=root)
        if progress is not None:
            loop.call_soon_threadsafe(sink, progress)

    return handle


def _event_text(event: Any) -> str:
    content = getattr(getattr(event, "data", None), "content", None)
    if not content:
        raise AssistantUnavailableError("Copilot returned no answer")
    return str(content)


class CopilotAssistantAgent:
    """Assistant agent backed by one persistent Copilot session; turns are serialised by a lock."""

    def __init__(self, settings: AssistantSettings, *, sdk_loader: Callable[[], Sdk] = load_sdk) -> None:
        self._settings = settings
        self._sdk_loader = sdk_loader
        self._sdk: Sdk | None = None
        self._client: Any = None
        self._session: Any = None
        self._lock = asyncio.Lock()

    async def ask(self, prompt: str, *, on_progress: ProgressSink | None = None) -> str:
        async with self._lock:
            session = await self._ensure_session()
            unsubscribe = None
            if on_progress is not None:
                handler = _progress_handler(on_progress, loop=asyncio.get_running_loop(), root=self._settings.working_directory)
                unsubscribe = session.on(handler)
            try:
                event = await session.send_and_wait(prompt, timeout=self._settings.timeout_s)
            except Exception as error:
                raise AssistantUnavailableError(f"Copilot request failed: {error}") from error
            finally:
                if unsubscribe is not None:
                    unsubscribe()
            return _event_text(event)

    async def reset(self) -> None:
        async with self._lock:
            client = await self._ensure_client()
            await self._disconnect_session()
            try:
                await client.delete_session(self._settings.session_id)
            except Exception:  # nothing to delete is fine
                pass
            self._session = await self._open_session(client, resume=False)

    async def close(self) -> None:
        async with self._lock:
            await self._disconnect_session()
            if self._client is not None:
                await self._client.stop()
                self._client = None

    async def _ensure_client(self) -> Any:
        if self._client is not None:
            return self._client
        self._sdk = self._sdk_loader()
        client = self._sdk.client_type(working_directory=self._settings.working_directory, env=runtime_env(os.environ))
        try:
            await client.start()
            status = await client.get_auth_status()
        except Exception as error:
            raise AssistantUnavailableError(f"Copilot runtime failed to start: {error}") from error
        if not status.isAuthenticated:
            await client.stop()
            raise AssistantUnavailableError(f"Copilot is not signed in: {status.statusMessage or 'run copilot login'}")
        self._client = client
        return client

    async def _ensure_session(self) -> Any:
        client = await self._ensure_client()
        if self._session is None:
            known = {metadata.session_id for metadata in await client.list_sessions()}
            self._session = await self._open_session(client, resume=self._settings.session_id in known)
        return self._session

    async def _open_session(self, client: Any, *, resume: bool) -> Any:
        assert self._sdk is not None
        options = _session_options(self._sdk, self._settings)
        try:
            if resume:
                return await client.resume_session(self._settings.session_id, **options)
            return await client.create_session(session_id=self._settings.session_id, **options)
        except Exception as error:
            raise AssistantUnavailableError(f"Copilot session failed to open: {error}") from error

    async def _disconnect_session(self) -> None:
        if self._session is not None:
            await self._session.disconnect()
            self._session = None
