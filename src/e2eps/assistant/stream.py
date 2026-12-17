"""Streamed assistant turn: progress steps as the agent works, then the reply or an error."""

import asyncio
from collections.abc import AsyncGenerator, Callable
from typing import Any

from e2eps.assistant.agent import AssistantAgent, answer
from e2eps.assistant.models import AssistantProgress, AssistantReply, AssistantRequest

StreamEvent = dict[str, Any]


def progress_event(progress: AssistantProgress) -> StreamEvent:
    return {"type": "progress", **progress.model_dump()}


def reply_event(reply: AssistantReply) -> StreamEvent:
    return {"type": "reply", "reply": reply.model_dump(mode="json")}


def error_event(detail: str) -> StreamEvent:
    return {"type": "error", "detail": detail}


def _close_queue(queue: "asyncio.Queue[AssistantProgress | None]") -> Callable[["asyncio.Future[AssistantReply]"], None]:
    def done(turn: "asyncio.Future[AssistantReply]") -> None:
        if not turn.cancelled():
            turn.exception()  # retrieved here so a turn whose stream was dropped logs no warning
        queue.put_nowait(None)

    return done


async def answer_events(agent: AssistantAgent, request: AssistantRequest) -> AsyncGenerator[StreamEvent, None]:
    """Events of one turn: ``progress`` steps while the agent works, then one ``reply`` or ``error``.

    The turn keeps running if the consumer stops reading, so the persistent session is never left mid-turn.
    """
    queue: asyncio.Queue[AssistantProgress | None] = asyncio.Queue()
    turn = asyncio.ensure_future(answer(agent, request, on_progress=queue.put_nowait))
    turn.add_done_callback(_close_queue(queue))
    while (progress := await queue.get()) is not None:
        yield progress_event(progress)
    try:
        reply = turn.result()
    except Exception as error:  # the stream has already started, so failures travel as an event, not a status code
        yield error_event(str(error))
        return
    yield reply_event(reply)
