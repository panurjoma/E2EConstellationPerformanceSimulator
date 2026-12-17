import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from e2eps.assistant import copilot_agent
from e2eps.assistant.agent import AssistantUnavailableError
from e2eps.assistant.copilot_agent import (
    DEFAULT_MODEL,
    MODEL_ENV,
    READ_ONLY_TOOLS,
    SESSION_ID,
    VALIDATE_TOOL,
    WORKDIR_ENV,
    AssistantSettings,
    CopilotAssistantAgent,
    Sdk,
    ValidateStudyParams,
    _event_text,
    _event_type,
    _progress_handler,
    _session_options,
    _validate_study,
    default_working_directory,
    load_sdk,
    runtime_env,
    settings_from_env,
)
from e2eps.assistant.models import AssistantProgress
from e2eps.assistant.prompt import SYSTEM_MESSAGE

SETTINGS = AssistantSettings(model="test-model", working_directory="/repo", timeout_s=5.0)


class FakeSession:
    def __init__(self, answer: Any) -> None:
        self.answer = answer
        self.prompts: list[tuple[str, float]] = []
        self.disconnected = False
        self.handlers: list[Any] = []

    def on(self, handler: Any) -> Any:
        self.handlers.append(handler)
        return lambda: self.handlers.remove(handler)

    async def send_and_wait(self, prompt: str, *, timeout: float) -> Any:
        self.prompts.append((prompt, timeout))
        for handler in list(self.handlers):
            handler(
                SimpleNamespace(
                    type=SimpleNamespace(value="tool.execution_start"), data=SimpleNamespace(tool_name="validate_study")
                )
            )
            handler(SimpleNamespace(type="session.idle", data=None))
        if isinstance(self.answer, Exception):
            raise self.answer
        return SimpleNamespace(data=SimpleNamespace(content=self.answer))

    async def disconnect(self) -> None:
        self.disconnected = True


class FakeClient:
    def __init__(self, *, existing: tuple[str, ...] = (), authenticated: bool = True, answer: Any = "hi") -> None:
        self.existing = existing
        self.authenticated = authenticated
        self.answer = answer
        self.calls: list[str] = []
        self.options: list[dict[str, Any]] = []
        self.sessions: list[FakeSession] = []
        self.kwargs: dict[str, Any] = {}

    def __call__(self, **kwargs: Any) -> "FakeClient":
        self.kwargs = kwargs
        return self

    async def start(self) -> None:
        self.calls.append("start")

    async def stop(self) -> None:
        self.calls.append("stop")

    async def get_auth_status(self) -> Any:
        return SimpleNamespace(isAuthenticated=self.authenticated, statusMessage=None)

    async def list_sessions(self) -> list[Any]:
        return [SimpleNamespace(session_id=session_id) for session_id in self.existing]

    async def _open(self, name: str, options: dict[str, Any]) -> FakeSession:
        self.calls.append(name)
        self.options.append(options)
        self.sessions.append(FakeSession(self.answer))
        return self.sessions[-1]

    async def create_session(self, *, session_id: str, **options: Any) -> FakeSession:
        return await self._open(f"create:{session_id}", options)

    async def resume_session(self, session_id: str, **options: Any) -> FakeSession:
        return await self._open(f"resume:{session_id}", options)

    async def delete_session(self, session_id: str) -> None:
        self.calls.append(f"delete:{session_id}")
        raise RuntimeError("no such session")


def _fake_define_tool(name: str, **kwargs: Any) -> dict[str, Any]:
    return {"name": name, **kwargs}


def _sdk(client: FakeClient) -> Sdk:
    return Sdk(client_type=client, approve_all=_approve, define_tool=_fake_define_tool)


def _approve(*_: Any) -> str:
    return "approved"


def _agent(client: FakeClient) -> CopilotAssistantAgent:
    return CopilotAssistantAgent(SETTINGS, sdk_loader=lambda: _sdk(client))


def test_settings_from_env_defaults_to_sonnet_and_the_given_directory() -> None:
    assert settings_from_env({}, default_directory="/repo") == AssistantSettings(model=DEFAULT_MODEL, working_directory="/repo")
    assert DEFAULT_MODEL == "claude-sonnet-5.5"


def test_settings_from_env_reads_the_overrides() -> None:
    settings = settings_from_env({MODEL_ENV: "gpt-x", WORKDIR_ENV: "/elsewhere"}, default_directory="/repo")

    assert (settings.model, settings.working_directory, settings.session_id) == ("gpt-x", "/elsewhere", SESSION_ID)


def test_default_working_directory_is_the_checkout_root() -> None:
    root = Path(__file__).parents[2]

    assert default_working_directory() == str(root)


def test_default_working_directory_falls_back_to_the_cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)

    assert default_working_directory(str(tmp_path / "a" / "b" / "c" / "module.py")) == str(tmp_path)


def test_runtime_env_drops_the_parent_cli_variables() -> None:
    env = {"PATH": "/bin", "COPILOT_HOME": "/h", "COPILOT_CLI_PATH": "/cli", "COPILOT_CLI": "1", "COPILOT_LOADER_PID": "7"}

    assert runtime_env(env) == {"PATH": "/bin", "COPILOT_HOME": "/h"}


def test_load_sdk_reports_a_missing_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(_: str) -> None:
        raise ImportError("no copilot")

    monkeypatch.setattr(copilot_agent.importlib, "import_module", missing)

    with pytest.raises(AssistantUnavailableError, match="poetry install --with assistant"):
        load_sdk()


def test_load_sdk_returns_the_entry_points(monkeypatch: pytest.MonkeyPatch) -> None:
    modules = {
        "copilot": SimpleNamespace(CopilotClient="client", PermissionHandler=SimpleNamespace(approve_all="approve")),
        "copilot.tools": SimpleNamespace(define_tool="define"),
    }
    monkeypatch.setattr(copilot_agent.importlib, "import_module", modules.__getitem__)

    assert load_sdk() == Sdk(client_type="client", approve_all="approve", define_tool="define")  # type: ignore[arg-type]


def test_validate_study_tool_returns_the_check_as_json(golden_study: dict[str, Any]) -> None:
    result = json.loads(_validate_study(ValidateStudyParams(study=golden_study)))

    assert result["errors"] == [] and result["validation"]["valid"] is True


def test_session_options_allow_only_read_tools_and_validation() -> None:
    options = _session_options(_sdk(FakeClient()), SETTINGS)

    assert options["available_tools"] == [*READ_ONLY_TOOLS, VALIDATE_TOOL]
    assert options["model"] == "test-model" and options["working_directory"] == "/repo"
    assert options["system_message"] == {"mode": "append", "content": SYSTEM_MESSAGE}
    assert options["on_permission_request"] is _approve
    assert options["streaming"] is True
    [tool] = options["tools"]
    assert tool["name"] == VALIDATE_TOOL and tool["params_type"] is ValidateStudyParams and tool["skip_permission"]


def test_event_text_returns_the_content_or_fails_when_empty() -> None:
    assert _event_text(SimpleNamespace(data=SimpleNamespace(content="ok"))) == "ok"
    for event in (None, SimpleNamespace(data=SimpleNamespace(content=""))):
        with pytest.raises(AssistantUnavailableError, match="no answer"):
            _event_text(event)


def test_ask_creates_the_session_once_in_the_repository(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("COPILOT_CLI_PATH", "/parent/copilot")
    client = FakeClient()
    agent = _agent(client)

    async def two_turns() -> list[str]:
        return [await agent.ask("one"), await agent.ask("two")]

    assert asyncio.run(two_turns()) == ["hi", "hi"]
    assert client.kwargs["working_directory"] == "/repo"
    assert "COPILOT_CLI_PATH" not in client.kwargs["env"]
    assert client.calls == ["start", f"create:{SESSION_ID}"]
    assert client.sessions[0].prompts == [("one", 5.0), ("two", 5.0)]


def test_ask_resumes_an_existing_session() -> None:
    client = FakeClient(existing=(SESSION_ID,))

    asyncio.run(_agent(client).ask("again"))

    assert client.calls == ["start", f"resume:{SESSION_ID}"]


def test_ask_fails_when_not_signed_in() -> None:
    client = FakeClient(authenticated=False)

    with pytest.raises(AssistantUnavailableError, match="not signed in"):
        asyncio.run(_agent(client).ask("hello"))
    assert client.calls == ["start", "stop"]


def test_ask_wraps_runtime_failures() -> None:
    with pytest.raises(AssistantUnavailableError, match="request failed: boom"):
        asyncio.run(_agent(FakeClient(answer=RuntimeError("boom"))).ask("hello"))


def test_start_and_session_failures_are_unavailable() -> None:
    class BrokenStart(FakeClient):
        async def start(self) -> None:
            raise OSError("no runtime")

    class BrokenSession(FakeClient):
        async def create_session(self, *, session_id: str, **options: Any) -> FakeSession:
            raise RuntimeError("bad model")

    with pytest.raises(AssistantUnavailableError, match="failed to start: no runtime"):
        asyncio.run(_agent(BrokenStart()).ask("hello"))
    with pytest.raises(AssistantUnavailableError, match="failed to open: bad model"):
        asyncio.run(_agent(BrokenSession()).ask("hello"))


def test_reset_deletes_the_session_and_opens_a_new_one() -> None:
    client = FakeClient()
    agent = _agent(client)

    async def ask_then_reset() -> None:
        await agent.ask("one")
        await agent.reset()
        await agent.ask("two")

    asyncio.run(ask_then_reset())

    assert client.calls == ["start", f"create:{SESSION_ID}", f"delete:{SESSION_ID}", f"create:{SESSION_ID}"]
    assert client.sessions[0].disconnected
    assert client.sessions[1].prompts == [("two", 5.0)]


def test_close_disconnects_and_stops_the_client_and_is_safe_when_unused() -> None:
    client = FakeClient()
    agent = _agent(client)

    async def ask_then_close() -> None:
        await agent.ask("one")
        await agent.close()

    asyncio.run(ask_then_close())
    asyncio.run(_agent(FakeClient()).close())

    assert client.sessions[0].disconnected and client.calls[-1] == "stop"


def test_event_type_reads_enum_values_and_plain_strings() -> None:
    assert _event_type(SimpleNamespace(type=SimpleNamespace(value="assistant.message"))) == "assistant.message"
    assert _event_type(SimpleNamespace(type="session.idle")) == "session.idle"
    assert _event_type(object()) == ""


def test_progress_handler_forwards_only_displayable_steps_on_the_loop() -> None:
    steps: list[AssistantProgress] = []

    async def run() -> None:
        handle = _progress_handler(steps.append, loop=asyncio.get_running_loop(), root="/repo")
        handle(
            SimpleNamespace(type="tool.execution_start", data=SimpleNamespace(tool_name="view", arguments={"path": "/repo/a.py"}))
        )
        handle(SimpleNamespace(type="session.idle", data=None))
        await asyncio.sleep(0)

    asyncio.run(run())

    assert steps == [AssistantProgress(kind="tool", text="Reading a.py")]


def test_ask_reports_progress_and_unsubscribes_after_the_turn() -> None:
    client = FakeClient()
    agent = _agent(client)
    steps: list[AssistantProgress] = []

    async def turn() -> str:
        text = await agent.ask("go", on_progress=steps.append)
        await asyncio.sleep(0)
        return text

    assert asyncio.run(turn()) == "hi"
    assert steps == [AssistantProgress(kind="tool", text="Validating the proposed study")]
    assert client.sessions[0].handlers == []


def test_ask_unsubscribes_when_the_turn_fails() -> None:
    client = FakeClient(answer=RuntimeError("boom"))

    with pytest.raises(AssistantUnavailableError):
        asyncio.run(_agent(client).ask("go", on_progress=lambda _: None))
    assert client.sessions[0].handlers == []
