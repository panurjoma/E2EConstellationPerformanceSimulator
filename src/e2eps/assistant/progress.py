"""Live progress of an assistant turn: agent session events mapped to short steps the user can follow."""

import os
from collections.abc import Mapping
from typing import Any

from e2eps.assistant.models import AssistantProgress
from e2eps.assistant.prompt import split_reply

MAX_DETAIL_CHARS = 160


def _shorten(text: str, *, limit: int = MAX_DETAIL_CHARS) -> str:
    return text if len(text) <= limit else f"{text[: limit - 1]}…"


def _relative(path: str, *, root: str | None) -> str:
    if root is None or not os.path.isabs(path):
        return path
    relative = os.path.relpath(path, root)
    return path if relative.startswith("..") else relative


def tool_summary(*, name: str, arguments: Any, root: str | None = None) -> str:
    """Readable line for a call of tool ``name``; paths under ``root`` are shown relative to it."""
    args: Mapping[str, Any] = arguments if isinstance(arguments, Mapping) else {}
    path = _relative(str(args["path"]), root=root) if args.get("path") else ""
    if name == "view" and path:
        summary = f"Reading {path}"
    elif name == "grep" and args.get("pattern"):
        summary = f"Searching for '{args['pattern']}'" + (f" in {path}" if path else "")
    elif name == "glob" and args.get("pattern"):
        summary = f"Listing files matching {args['pattern']}" + (f" in {path}" if path else "")
    elif name == "validate_study":
        summary = "Validating the proposed study"
    else:
        summary = f"Running {name}"
    return _shorten(summary)


def progress_from_event(*, event_type: str, data: Any, root: str | None = None) -> AssistantProgress | None:
    """Progress step of one session event, or ``None`` for events the user does not need to see."""
    if event_type == "assistant.message_delta":
        chunk = getattr(data, "delta_content", None)
        return AssistantProgress(kind="delta", text=chunk) if chunk else None
    if event_type == "assistant.intent":
        intent = getattr(data, "intent", None)
        return AssistantProgress(kind="intent", text=_shorten(intent)) if intent else None
    if event_type == "assistant.message":
        text, _ = split_reply(getattr(data, "content", None) or "")
        return AssistantProgress(kind="message", text=text.strip()) if text.strip() else None
    if event_type == "tool.execution_start":
        name = getattr(data, "tool_name", None)
        if not name:
            return None
        return AssistantProgress(kind="tool", text=tool_summary(name=name, arguments=getattr(data, "arguments", None), root=root))
    return None
