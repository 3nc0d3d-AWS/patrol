"""The patrol loop: check each target and, when down, remediate within bounds."""

from __future__ import annotations

import time
from collections.abc import Callable

from .checks import run_check
from .executors import Executor
from .models import Config, Target, TargetReport


def run_once(
    config: Config,
    executor: Executor,
    apply: bool = False,
    state: dict | None = None,
    now: Callable[[], float] = time.monotonic,
) -> list[TargetReport]:
    """Run every target's check once.

    ``state`` carries per-target remediation bookkeeping (attempts + last-run
    time) between cycles, so pass the same dict across calls in a loop.
    """
    if state is None:
        state = {}

    reports: list[TargetReport] = []
    for target in config.targets:
        healthy, detail = run_check(target, executor)
        report = TargetReport(name=target.name, healthy=healthy, detail=detail)
        if not healthy and target.remediation is not None:
            _remediate(target, executor, apply, state, now, report)
        reports.append(report)
    return reports


def _remediate(
    target: Target,
    executor: Executor,
    apply: bool,
    state: dict,
    now: Callable[[], float],
    report: TargetReport,
) -> None:
    rem = target.remediation
    book = state.setdefault(target.name, {"attempts": 0, "last": None})

    if book["last"] is not None and (now() - book["last"]) < rem.cooldown_seconds:
        report.remediation_detail = f"in cooldown ({rem.cooldown_seconds:g}s); skipping"
        return
    if book["attempts"] >= rem.max_attempts:
        report.remediation_detail = f"max attempts ({rem.max_attempts}) reached; not retrying"
        return
    if not apply:
        report.remediation_detail = f"DRY-RUN: would run `{rem.command}`"
        return

    book["attempts"] += 1
    book["last"] = now()
    result = executor.run(rem.command)
    report.remediated = result.exit_code == 0
    report.remediation_detail = f"ran `{rem.command}` -> exit {result.exit_code} (attempt {book['attempts']})"
