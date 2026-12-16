"""Command line entry point (ADR-E2EPS-031, 033):

- ``python -m e2eps run --plan P --scenario S --time-base T [--out report.json]`` evaluates a plan;
- ``python -m e2eps validate --plan P --scenario S --time-base T [--out validation.json]`` only checks it.

Exit codes: 0 success (or valid plan), 1 plan rejected by the Constraint Validator, 2 invalid or unreadable inputs.
"""

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from e2eps import __version__
from e2eps.kpi.stats import DEFAULT_PERCENTILES
from e2eps.pipeline.run import SimulationResult, run_simulation
from e2eps.plan.models import Plan, TimeBase
from e2eps.scenario.models import Scenario
from e2eps.validation.validate import validate_plan
from e2eps.validation.violations import PlanRejectedError, ValidationReport


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="e2eps", description="End-to-End Performance Simulator")
    parser.add_argument("--version", action="version", version=f"e2eps {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="validate and evaluate a plan on a scenario and report KPIs")
    _add_inputs(run, out_help="write the KPI report JSON here")
    run.add_argument("--percentiles", type=float, nargs="+", default=list(DEFAULT_PERCENTILES), help="KPI percentiles")
    validate = commands.add_parser("validate", help="check a plan against the scenario constraints without evaluating it")
    _add_inputs(validate, out_help="write the validation report JSON here")
    return parser


def _add_inputs(command: argparse.ArgumentParser, *, out_help: str) -> None:
    command.add_argument("--plan", type=Path, required=True, help="plan JSON")
    command.add_argument("--scenario", type=Path, required=True, help="scenario JSON")
    command.add_argument("--time-base", type=Path, required=True, help="time base JSON (epoch, window, step)")
    command.add_argument("--out", type=Path, help=out_help)
    command.add_argument("-v", "--verbose", action="store_true", help="log progress")


def summary_lines(result: SimulationResult) -> list[str]:
    """One line for the run and one per carrier: availability, mean throughput, demand satisfaction, reason counts."""
    run = result.kpis.run
    lines = [
        f"run: {result.offsets_s.size} steps, availability {run.available_fraction:.4f}, "
        f"throughput {run.throughput_mean_bps / 1e6:.3f} Mbps, demand satisfaction {run.demand_satisfaction:.4f}"
    ]
    for carrier, record in zip(result.carriers, result.kpis.carriers, strict=True):
        reasons = ", ".join(f"{name} {count}" for name, count in carrier.reason_counts().items())
        lines.append(
            f"carrier {carrier.carrier_id}: availability {record.available_fraction:.4f}, "
            f"throughput {record.throughput_mean_bps / 1e6:.3f} Mbps, reasons [{reasons}]"
        )
    return lines


def violation_lines(report: ValidationReport) -> list[str]:
    """A verdict line, then one line per violation tagged ``reject`` (tiers 0 and 1) or ``flag`` (tier 2)."""
    verdict = "valid" if report.valid else "rejected"
    lines = [f"validation: {verdict}, {len(report.rejections())} rejections, {len(report.violations)} violations"]
    rejections = set(report.rejections())
    for violation in report.violations:
        action = "reject" if violation in rejections else "flag"
        lines.append(f"{action} tier {violation.tier.value} {violation.rule.value}: {violation.message}")
    return lines


def _inputs(args: argparse.Namespace) -> tuple[Plan, Scenario, TimeBase]:
    return (
        Plan.model_validate_json(args.plan.read_text()),
        Scenario.model_validate_json(args.scenario.read_text()),
        TimeBase.model_validate_json(args.time_base.read_text()),
    )


def _validate(args: argparse.Namespace) -> int:
    report = validate_plan(*_inputs(args))
    if args.out is not None:
        args.out.write_text(report.model_dump_json(indent=2))
    print("\n".join(violation_lines(report)))
    return 0 if report.valid else 1


def _run(args: argparse.Namespace) -> int:
    result = run_simulation(*_inputs(args), percentiles=tuple(args.percentiles))
    if args.out is not None:
        args.out.write_text(result.kpis.model_dump_json(indent=2))
    print("\n".join(summary_lines(result)))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Parse ``argv`` and run the command. Returns 0 on success, 1 when the plan is rejected (violations on stderr for
    ``run``, stdout for ``validate``), 2 on invalid inputs (message on stderr)."""
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    try:
        return _validate(args) if args.command == "validate" else _run(args)
    except PlanRejectedError as error:
        print("e2eps: plan rejected\n" + "\n".join(violation_lines(error.report)), file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"e2eps: error: {error}", file=sys.stderr)
        return 2
