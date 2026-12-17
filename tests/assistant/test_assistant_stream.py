import asyncio
from typing import Any

from e2eps.assistant.agent import AssistantUnavailableError
from e2eps.assistant.models import AssistantProgress, AssistantReply, AssistantRequest, ProgressSink
from e2eps.assistant.stream import _close_queue, answer_events, error_event, progress_event, reply_event

STEP = AssistantProgress(kind="tool", text="Reading a.py")


class StreamingAgent:
    def __init__(self, *, failure: Exception | None = None) -> None:
        self.failure = failure
        self.finished = False

    async def ask(self, prompt: str, *, on_progress: ProgressSink | None = None) -> str:
        assert on_progress is not None
        on_progress(STEP)
        await asyncio.sleep(0)
        on_progress(AssistantProgress(kind="delta", text="Do"))
        if self.failure is not None:
            raise self.failure
        self.finished = True
        return "Done."

    async def reset(self) -> None:
        return None

    async def close(self) -> None:
        return None


async def _collect(agent: StreamingAgent) -> list[dict[str, Any]]:
    return [event async for event in answer_events(agent, AssistantRequest(message="Go"))]


def test_event_builders_tag_each_event() -> None:
    assert progress_event(STEP) == {"type": "progress", "kind": "tool", "text": "Reading a.py"}
    assert reply_event(AssistantReply(reply="Hi"))["reply"] == {"reply": "Hi", "proposal": None, "validation": None, "errors": []}
    assert error_event("down") == {"type": "error", "detail": "down"}


def test_answer_events_stream_progress_then_the_reply() -> None:
    events = asyncio.run(_collect(StreamingAgent()))

    assert events[:2] == [progress_event(STEP), {"type": "progress", "kind": "delta", "text": "Do"}]
    assert events[2]["type"] == "reply" and events[2]["reply"]["reply"] == "Done."
    assert len(events) == 3


def test_answer_events_end_with_an_error_event_when_the_turn_fails() -> None:
    events = asyncio.run(_collect(StreamingAgent(failure=AssistantUnavailableError("not signed in"))))

    assert events[-1] == error_event("not signed in")


def test_answer_events_let_the_turn_finish_when_the_consumer_stops() -> None:
    agent = StreamingAgent()

    async def first_then_drop() -> None:
        stream = answer_events(agent, AssistantRequest(message="Go"))
        assert await anext(stream) == progress_event(STEP)
        await stream.aclose()
        await asyncio.sleep(0.01)

    asyncio.run(first_then_drop())

    assert agent.finished


def test_close_queue_ends_the_stream_and_retrieves_failures() -> None:
    async def run() -> list[Any]:
        queue: asyncio.Queue[AssistantProgress | None] = asyncio.Queue()
        failed: asyncio.Future[AssistantReply] = asyncio.get_running_loop().create_future()
        failed.set_exception(RuntimeError("boom"))
        cancelled: asyncio.Future[AssistantReply] = asyncio.get_running_loop().create_future()
        cancelled.cancel()
        _close_queue(queue)(failed)
        _close_queue(queue)(cancelled)
        return [queue.get_nowait(), queue.get_nowait()]

    assert asyncio.run(run()) == [None, None]
