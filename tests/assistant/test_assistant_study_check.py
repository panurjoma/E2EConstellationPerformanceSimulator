import json
from typing import Any

from pydantic import BaseModel, ValidationError

from e2eps.assistant.study_check import _validation_messages, check_study, parse_study_json, validation_tool_result


def test_parse_study_json_returns_the_object() -> None:
    assert parse_study_json('{"plan": {}}') == ({"plan": {}}, ())


def test_parse_study_json_reports_invalid_json_and_non_objects() -> None:
    study, errors = parse_study_json("{oops")
    assert study is None and errors[0].startswith("proposal is not valid JSON")
    assert parse_study_json("[1]") == (None, ("proposal is not a JSON object",))


def test_check_study_validates_the_golden_study(golden_study: dict[str, Any]) -> None:
    report, errors = check_study(golden_study)

    assert errors == ()
    assert report is not None and report.valid


def test_check_study_reports_missing_keys() -> None:
    assert check_study({"plan": {}}) == (None, ("missing key 'scenario'", "missing key 'time_base'"))


def test_check_study_reports_schema_errors_with_their_location(golden_study: dict[str, Any]) -> None:
    golden_study["time_base"] = {"step_s": "fast"}

    report, errors = check_study(golden_study)

    assert report is None
    assert errors and all(":" in error for error in errors)


def test_validation_tool_result_has_the_report_or_the_errors(golden_study: dict[str, Any]) -> None:
    valid = json.loads(validation_tool_result(golden_study))
    assert valid["errors"] == [] and valid["validation"]["valid"] is True

    broken = json.loads(validation_tool_result({}))
    assert "validation" not in broken and len(broken["errors"]) == 3


def test_validation_messages_join_the_location_and_the_message() -> None:
    class Model(BaseModel):
        value: int

    try:
        Model.model_validate({"value": "x"})
    except ValidationError as error:
        assert _validation_messages(error)[0].startswith("value: ")
