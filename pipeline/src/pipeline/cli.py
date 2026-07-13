"""Pipeline command-line entrypoint.

Usage::

    python -m pipeline.cli ingest --competition "UEFA Euro" --season 2024
    python -m pipeline.cli compute --match-id 3788741
    python -m pipeline.cli plot --match-id 3788741

Phase 0 wires up the argument parser and subcommand dispatch. Each subcommand is
implemented in its own phase (ingest → Phase 1, compute → Phase 2, plot → Phase 3).
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence


def _not_implemented(name: str) -> int:
    print(f"`{name}` is scaffolded but not implemented yet (see SPEC.md phases).")
    return 0


def cmd_ingest(args: argparse.Namespace) -> int:
    return _not_implemented("ingest")


def cmd_compute(args: argparse.Namespace) -> int:
    return _not_implemented("compute")


def cmd_plot(args: argparse.Namespace) -> int:
    return _not_implemented("plot")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pipeline", description="Team Shape Analyzer pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ingest = sub.add_parser("ingest", help="Download + load competitions/matches/events")
    p_ingest.add_argument("--competition", required=True, help='e.g. "UEFA Euro"')
    p_ingest.add_argument("--season", required=True, help="e.g. 2024")
    p_ingest.set_defaults(func=cmd_ingest)

    p_compute = sub.add_parser("compute", help="Compute tactical metrics for a match")
    p_compute.add_argument("--match-id", type=int, required=True)
    p_compute.set_defaults(func=cmd_compute)

    p_plot = sub.add_parser("plot", help="Export static PNG artifacts for a match")
    p_plot.add_argument("--match-id", type=int, required=True)
    p_plot.set_defaults(func=cmd_plot)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
