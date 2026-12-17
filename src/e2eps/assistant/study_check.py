"""Parse and validate a proposed study with the Constraint Validator."""

import json
from typing import Any

from pydantic import ValidationError

from e2eps.plan.models import Plan, TimeBase
from e2eps.scenario.models import Scenario
from e2eps.validation.validate import validate_plan
from e2eps.validation.violations import ValidationReport

STUDY_KEYS = ("scenario", "plan", "time_base")


def parse_study_json(raw: str) -> tuple[dict[str, Any] | None, tuple[str, ...]]:
    """The study object in ``raw`` JSON, or ``None`` and the reason it is not one."""
    try:
        study = json.loads(raw)
    except json.JSONDecodeError as error:
        return None, (f"proposal is not valid JSON: {error}",)
    if not isinstance(study, dict):
        return None, ("proposal is not a JSON object",)
    return study, ()


def check_study(study: dict[str, Any]) -> tuple[ValidationReport | None, tuple[str, ...]]:
    """Validation report of ``study``, or ``None`` and the errors that stop it parsing into the models."""
    missing = tuple(f"missing key '{key}'" for key in STUDY_KEYS if key not in study)
    if missing:
        return None, missing
    try:
        scenario = Scenario.model_validate(study["scenario"])
        plan = Plan.model_validate(study["plan"])
        time_base = TimeBase.model_validate(study["time_base"])
        return validate_plan(plan, scenario, time_base), ()
    except ValidationError as error:
        return None, _validation_messages(error)
    except ValueError as error:
        return None, (str(error),)


def validation_tool_result(study: dict[str, Any]) -> str:
    """``check_study`` of ``study`` as compact JSON text, the result of the agent's validate_study tool."""
    report, errors = check_study(study)
    body: dict[str, Any] = {"errors": list(errors)}
    if report is not None:
        body["validation"] = report.model_dump(mode="json")
    return json.dumps(body, separators=(",", ":"))


def _validation_messages(error: ValidationError) -> tuple[str, ...]:
    return tuple(f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}" for item in error.errors())
