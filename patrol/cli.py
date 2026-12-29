"""Command-line interface: `python -m patrol`."""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict

from .config import load_config
from .engine import run_once
from .executors import LocalExecutor
from .models import TargetReport


def _emit(reports: list[TargetReport], as_json: bool) -> None:
    if as_json:
        print(json.dumps([asdict(r) for r in reports], indent=2))
        return
    for report in reports:
        status = "OK " if report.healthy else "DOWN"
        line = f"[{status}] {report.name}: {report.detail}"
        if report.remediation_detail:
            line += f"\n       -> {report.remediation_detail}"
        print(line)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="patrol", description="Config-driven health checks with safe auto-remediation."
    )
    parser.add_argument("config", help="path to a patrol YAML config")
    parser.add_argument("--apply", action="store_true", help="actually run remediations (default: dry-run)")
    parser.add_argument("--loop", action="store_true", help="run continuously on the configured interval")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a text report")
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    executor = LocalExecutor()
    state: dict = {}

    if args.loop:
        try:
            while True:
                _emit(run_once(config, executor, apply=args.apply, state=state), args.json)
                time.sleep(config.interval)
        except KeyboardInterrupt:
            return 0

    reports = run_once(config, executor, apply=args.apply, state=state)
    _emit(reports, args.json)
    return 0 if all(r.healthy for r in reports) else 1


if __name__ == "__main__":
    raise SystemExit(main())
