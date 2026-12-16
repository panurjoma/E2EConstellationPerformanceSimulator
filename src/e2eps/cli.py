"""Command line entry point: ``python -m e2eps run --plan P --scenario S --time-base T [--out report.json]``
(ADR-E2EPS-031)."""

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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="e2eps", description="End-to-End Performance Simulator")
    parser.add_argument("--version", action="version", version=f"e2eps {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="evaluate a plan on a scenario and report KPIs")
    run.add_argument("--plan", type=Path, required=True, help="plan JSON")
    run.add_argument("--scenario", type=Path, required=True, help="scenario JSON")
    run.add_argument("--time-base", type=Path, required=True, help="time base JSON (epoch, window, step)")
    run.add_argument("--out", type=Path, help="write the KPI report JSON here")
    run.add_argument("--percentiles", type=float, nargs="+", default=list(DEFAULT_PERCENTILES), help="KPI percentiles")
    run.add_argument("-v", "--verbose", action="store_true", help="log progress")
    return parser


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


def _run(args: argparse.Namespace) -> int:
    result = run_simulation(
        Plan.model_validate_json(args.plan.read_text()),
        Scenario.model_validate_json(args.scenario.read_text()),
        TimeBase.model_validate_json(args.time_base.read_text()),
        percentiles=tuple(args.percentiles),
    )
    if args.out is not None:
        args.out.write_text(result.kpis.model_dump_json(indent=2))
    print("\n".join(summary_lines(result)))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Parse ``argv`` and run the command. Returns 0 on success, 2 on invalid inputs (message on stderr)."""
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    try:
        return _run(args)
    except (OSError, ValueError) as error:
        print(f"e2eps: error: {error}", file=sys.stderr)
        return 2
