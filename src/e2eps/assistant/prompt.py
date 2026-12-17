"""Pure prompt building and proposal extraction for the assistant agent."""

import json
import re
from typing import Any

PROPOSAL_FENCE = "e2eps-study"

SYSTEM_MESSAGE = f"""You are the E2EPS scenario generator assistant, embedded in the Study builder of the
E2EConstellationPerformanceSimulator. You help the user create or modify a study: a JSON object with the keys
"scenario", "plan" and "time_base".

Format sources (read them with your read-only tools when needed):
- src/e2eps/scenario/models.py: scenario (constellation, satellites, gateways, user terminals, terminals, spectrum);
- src/e2eps/plan/models.py: plan (carriers and their single path) and time base;
- frontend/public/examples/basic, frontend/public/examples/constellation and frontend/public/examples/caribbean:
  complete reference studies (caribbean has a moving maritime terminal).

Rules:
- Never modify files; you only read the repository and answer.
- Before proposing a study, call the validate_study tool and fix every rejecting violation you can.
- When you propose a study, put the complete study (scenario, plan and time_base) as JSON in one fenced block
  opened with ```{PROPOSAL_FENCE} and closed with ```. Put at most one such block per answer.
- Keep explanations short: what you changed, why, and any remaining warning.
"""

_PROPOSAL_BLOCK = re.compile(r"```" + re.escape(PROPOSAL_FENCE) + r"[ \t]*\n(.*?)\n?```", re.DOTALL)


def build_prompt(*, message: str, draft: dict[str, Any] | None) -> str:
    """User turn sent to the agent: the message, followed by the current builder draft when there is one."""
    if draft is None:
        return message
    return f"{message}\n\nCurrent builder draft (JSON):\n```json\n{json.dumps(draft, separators=(',', ':'))}\n```"


def split_reply(text: str) -> tuple[str, str | None]:
    """Answer text without the proposal block, and the raw JSON of the last proposal block (``None`` if absent)."""
    blocks = _PROPOSAL_BLOCK.findall(text)
    if not blocks:
        return text.strip(), None
    return _PROPOSAL_BLOCK.sub("", text).strip(), blocks[-1]
