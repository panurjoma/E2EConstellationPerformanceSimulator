from types import SimpleNamespace

import pytest

from e2eps.assistant.models import AssistantProgress
from e2eps.assistant.progress import MAX_DETAIL_CHARS, _relative, _shorten, progress_from_event, tool_summary
from e2eps.assistant.prompt import PROPOSAL_FENCE


def test_shorten_keeps_short_text_and_cuts_long_text_with_an_ellipsis() -> None:
    assert _shorten("abc", limit=5) == "abc"
    assert _shorten("abcdefgh", limit=5) == "abcd…"


def test_relative_shows_paths_under_the_root_relative_to_it() -> None:
    assert _relative("/repo/src/a.py", root="/repo") == "src/a.py"
    assert _relative("/elsewhere/a.py", root="/repo") == "/elsewhere/a.py"
    assert _relative("src/a.py", root="/repo") == "src/a.py"
    assert _relative("/repo/a.py", root=None) == "/repo/a.py"


@pytest.mark.parametrize(
    ("name", "arguments", "expected"),
    [
        ("view", {"path": "/repo/src/plan.py"}, "Reading src/plan.py"),
        ("grep", {"pattern": "Carrier", "path": "/repo/src"}, "Searching for 'Carrier' in src"),
        ("grep", {"pattern": "Carrier"}, "Searching for 'Carrier'"),
        ("glob", {"pattern": "**/*.json"}, "Listing files matching **/*.json"),
        ("glob", {"pattern": "*.json", "path": "/repo/examples"}, "Listing files matching *.json in examples"),
        ("validate_study", {"study": {}}, "Validating the proposed study"),
        ("view", None, "Running view"),
        ("report_intent", {}, "Running report_intent"),
    ],
)
def test_tool_summary_describes_each_tool(name: str, arguments: object, expected: str) -> None:
    assert tool_summary(name=name, arguments=arguments, root="/repo") == expected


def test_tool_summary_is_bounded() -> None:
    assert len(tool_summary(name="grep", arguments={"pattern": "x" * 500})) == MAX_DETAIL_CHARS


def test_progress_from_event_maps_deltas_intents_and_tools() -> None:
    delta = progress_from_event(event_type="assistant.message_delta", data=SimpleNamespace(delta_content='{"pl'))
    intent = progress_from_event(event_type="assistant.intent", data=SimpleNamespace(intent="Adding a gateway"))
    tool = progress_from_event(
        event_type="tool.execution_start", data=SimpleNamespace(tool_name="view", arguments={"path": "/r/a.py"}), root="/r"
    )

    assert delta == AssistantProgress(kind="delta", text='{"pl')
    assert intent == AssistantProgress(kind="intent", text="Adding a gateway")
    assert tool == AssistantProgress(kind="tool", text="Reading a.py")


def test_progress_from_event_strips_the_proposal_from_messages() -> None:
    content = f"Validated, here it is.\n```{PROPOSAL_FENCE}\n{{}}\n```"

    message = progress_from_event(event_type="assistant.message", data=SimpleNamespace(content=content))

    assert message == AssistantProgress(kind="message", text="Validated, here it is.")


@pytest.mark.parametrize(
    ("event_type", "data"),
    [
        ("assistant.message_delta", SimpleNamespace(delta_content="")),
        ("assistant.intent", SimpleNamespace(intent=None)),
        ("assistant.message", SimpleNamespace(content="")),
        ("assistant.message", SimpleNamespace(content=None)),
        ("tool.execution_start", SimpleNamespace(tool_name="")),
        ("session.idle", None),
    ],
)
def test_progress_from_event_skips_empty_and_other_events(event_type: str, data: object) -> None:
    assert progress_from_event(event_type=event_type, data=data) is None
