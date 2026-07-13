"""Phase 0 smoke tests: the package imports and the CLI parser wires up."""

from __future__ import annotations

import pytest

from pipeline import __version__
from pipeline.cli import build_parser, main


def test_version() -> None:
    assert __version__ == "0.1.0"


def test_cli_parses_ingest() -> None:
    parser = build_parser()
    args = parser.parse_args(["ingest", "--competition", "UEFA Euro", "--season", "2024"])
    assert args.command == "ingest"
    assert args.competition == "UEFA Euro"
    assert args.season == "2024"


def test_cli_requires_subcommand() -> None:
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args([])


def test_cli_main_ingest_runs() -> None:
    assert main(["ingest", "--competition", "UEFA Euro", "--season", "2024"]) == 0
