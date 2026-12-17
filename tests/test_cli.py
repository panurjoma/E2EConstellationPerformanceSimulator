import importlib
import json
import runpy
import sys
from pathlib import Path

import pytest

from e2eps import __version__
from e2eps.cli import build_parser, main

GOLDEN = Path(__file__).parent / "pipeline" / "golden"


def _args(*extra: str, command: str = "run", plan: Path = GOLDEN / "plan.json") -> list[str]:
    return [
        command,
        "--plan",
        str(plan),
        "--scenario",
        str(GOLDEN / "scenario.json"),
        "--time-base",
        str(GOLDEN / "time_base.json"),
        *extra,
    ]


def test_build_parser_requires_a_command() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args([])


def test_run_writes_report_and_prints_summary(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "report.json"
    assert main(_args("--out", str(out), "--percentiles", "50", "95", "-v")) == 0
    report = json.loads(out.read_text())
    assert report["percentiles"] == [50.0, 95.0]
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("run: 30 steps, availability ")
    assert lines[1].startswith("carrier c1: ") and lines[1].endswith("reasons [OK 37, HOP_DOWN 4]")
    assert lines[2].endswith("reasons [OK 15]")
    assert report["validation"]["valid"] is True


def test_run_without_out_only_prints(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(_args()) == 0
    assert len(capsys.readouterr().out.splitlines()) == 3


def test_run_reports_invalid_inputs(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    missing = tmp_path / "missing.json"
    args = _args()
    args[2] = str(missing)
    assert main(args) == 2
    assert "e2eps: error:" in capsys.readouterr().err


def _rejected_plan(tmp_path: Path) -> Path:
    data = json.loads((GOLDEN / "plan.json").read_text())
    data["entries"][2]["start_utc"] = "2026-01-01T00:00:00Z"
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(data))
    return path


def test_run_rejects_an_invalid_plan(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(_args(plan=_rejected_plan(tmp_path))) == 1
    err = capsys.readouterr().err.splitlines()
    assert err[0] == "e2eps: plan rejected"
    assert err[1].startswith("validation: rejected, 1 rejections, 1 violations")
    assert err[2].startswith("reject tier 0 terminal_carrier_overlap: terminal ut2 is on more than one carrier (c1, c2)")


def test_validate_prints_flags_and_writes_the_report(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "validation.json"
    assert main(_args("--out", str(out), command="validate")) == 0
    assert json.loads(out.read_text())["counts"] == {"power_budget": 1}
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "validation: valid, 0 rejections, 1 violations"
    assert lines[1].startswith("flag tier 2 power_budget: sat1 user antenna requests up to 240.0 W")


def test_validate_returns_one_for_a_rejected_plan(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(_args(command="validate", plan=_rejected_plan(tmp_path))) == 1
    assert capsys.readouterr().out.startswith("validation: rejected")


def test_module_entry_point_prints_version(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["e2eps", "--version"])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("e2eps", run_name="__main__")
    assert exit_info.value.code == 0
    assert capsys.readouterr().out.strip() == f"e2eps {__version__}"


def test_module_import_does_not_run_the_cli() -> None:
    assert importlib.import_module("e2eps.__main__").main is main
