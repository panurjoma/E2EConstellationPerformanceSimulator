"""Request and reply bodies of the assistant endpoint."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from e2eps.validation.violations import ValidationReport


class AssistantRequest(BaseModel):
    """``draft`` is the builder study as raw JSON, since a draft being edited may not parse yet."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    message: str = Field(min_length=1)
    draft: dict[str, Any] | None = None


class AssistantReply(BaseModel):
    """``proposal`` is the study the agent proposes, with its ``validation`` or the ``errors`` that stop it parsing."""

    model_config = ConfigDict(frozen=True)

    reply: str
    proposal: dict[str, Any] | None = None
    validation: ValidationReport | None = None
    errors: tuple[str, ...] = ()
