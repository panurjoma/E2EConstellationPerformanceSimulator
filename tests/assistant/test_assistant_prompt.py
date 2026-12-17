import json

from e2eps.assistant.prompt import PROPOSAL_FENCE, SYSTEM_MESSAGE, build_prompt, split_reply


def test_build_prompt_without_draft_is_the_message() -> None:
    assert build_prompt(message="Add a gateway", draft=None) == "Add a gateway"


def test_build_prompt_appends_the_draft_as_compact_json() -> None:
    prompt = build_prompt(message="Add a gateway", draft={"plan": {"entries": []}})

    assert prompt.startswith("Add a gateway\n\nCurrent builder draft (JSON):\n```json\n")
    assert json.dumps({"plan": {"entries": []}}, separators=(",", ":")) in prompt


def test_split_reply_without_block_returns_the_stripped_text() -> None:
    assert split_reply("  Just an answer.\n") == ("Just an answer.", None)


def test_split_reply_removes_the_block_and_returns_the_last_proposal() -> None:
    text = f'Draft one\n```{PROPOSAL_FENCE}\n{{"a": 1}}\n```\nthen\n```{PROPOSAL_FENCE}\n{{"a": 2}}\n```\nDone.'

    reply, raw = split_reply(text)

    assert raw == '{"a": 2}'
    assert PROPOSAL_FENCE not in reply
    assert reply.startswith("Draft one") and reply.endswith("Done.")


def test_split_reply_ignores_other_code_blocks() -> None:
    text = 'See:\n```json\n{"a": 1}\n```'

    assert split_reply(text) == (text, None)


def test_system_message_names_the_format_sources_and_the_fence() -> None:
    for source in ("src/e2eps/scenario/models.py", "src/e2eps/plan/models.py", "frontend/public/examples", "validate_study"):
        assert source in SYSTEM_MESSAGE
    assert f"```{PROPOSAL_FENCE}" in SYSTEM_MESSAGE
