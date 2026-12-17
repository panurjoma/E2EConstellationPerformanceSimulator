"""Agent port of the assistant and the service that turns a request into a reply."""

from typing import Protocol

from e2eps.assistant.models import AssistantReply, AssistantRequest, ProgressSink
from e2eps.assistant.prompt import build_prompt, split_reply
from e2eps.assistant.study_check import check_study, parse_study_json


class AssistantUnavailableError(RuntimeError):
    """The agent cannot answer: SDK not installed, not signed in, or the runtime failed."""


class AssistantAgent(Protocol):
    """One persistent conversation: ``ask`` sends a user turn, ``reset`` starts over, ``close`` frees resources.

    ``ask`` reports the agent's live steps to ``on_progress`` when given.
    """

    async def ask(self, prompt: str, *, on_progress: ProgressSink | None = None) -> str: ...

    async def reset(self) -> None: ...

    async def close(self) -> None: ...


async def answer(agent: AssistantAgent, request: AssistantRequest, *, on_progress: ProgressSink | None = None) -> AssistantReply:
    """Agent answer to ``request``, with its proposed study parsed and validated when it proposes one."""
    text = await agent.ask(build_prompt(message=request.message, draft=request.draft), on_progress=on_progress)
    reply, raw = split_reply(text)
    if raw is None:
        return AssistantReply(reply=reply)
    proposal, errors = parse_study_json(raw)
    if proposal is None:
        return AssistantReply(reply=reply, errors=errors)
    validation, errors = check_study(proposal)
    return AssistantReply(reply=reply, proposal=proposal, validation=validation, errors=errors)
