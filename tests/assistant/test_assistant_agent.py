import asyncio
from typing import Any

from e2eps.assistant.agent import answer
from e2eps.assistant.models import AssistantRequest
from e2eps.assistant.prompt import PROPOSAL_FENCE


class ScriptedAgent:
    def __init__(self, text: str) -> None:
        self.text = text
        self.prompts: list[str] = []

    async def ask(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.text

    async def reset(self) -> None:
        return None

    async def close(self) -> None:
        return None


def _block(body: str) -> str:
    return f"Here it is.\n```{PROPOSAL_FENCE}\n{body}\n```"


def test_answer_without_proposal_returns_the_text() -> None:
    agent = ScriptedAgent("Gateways need a dish.")

    reply = asyncio.run(answer(agent, AssistantRequest(message="Why?", draft={"plan": {}})))

    assert reply.reply == "Gateways need a dish." and reply.proposal is None and reply.validation is None
    assert agent.prompts[0].startswith("Why?\n\nCurrent builder draft")


def test_answer_validates_the_proposed_study(golden_study: dict[str, Any]) -> None:
    import json

    reply = asyncio.run(answer(ScriptedAgent(_block(json.dumps(golden_study))), AssistantRequest(message="Make one")))

    assert reply.reply == "Here it is."
    assert reply.proposal == golden_study
    assert reply.validation is not None and reply.validation.valid and reply.errors == ()


def test_answer_reports_a_proposal_that_is_not_json() -> None:
    reply = asyncio.run(answer(ScriptedAgent(_block("{nope")), AssistantRequest(message="Make one")))

    assert reply.proposal is None and reply.errors


def test_answer_keeps_a_proposal_that_does_not_parse_into_a_study() -> None:
    reply = asyncio.run(answer(ScriptedAgent(_block('{"plan": {}}')), AssistantRequest(message="Make one")))

    assert reply.proposal == {"plan": {}} and reply.validation is None and len(reply.errors) == 2
