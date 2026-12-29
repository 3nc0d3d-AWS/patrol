"""The remediation engine: dry-run, apply, attempt limits, cooldown."""

from __future__ import annotations

from patrol.engine import run_once
from patrol.executors import MockExecutor
from patrol.models import Check, CheckType, Config, Remediation, Target


def _config(max_attempts: int = 3, cooldown: float = 60.0) -> Config:
    target = Target(
        name="svc",
        check=Check(type=CheckType.command, command="check-svc"),
        remediation=Remediation(command="restart-svc", max_attempts=max_attempts, cooldown_seconds=cooldown),
    )
    return Config(targets=[target])


def test_healthy_target_is_not_remediated():
    executor = MockExecutor(responses={"check-svc": 0})
    reports = run_once(_config(), executor, apply=True)
    assert reports[0].healthy is True
    assert reports[0].remediated is False
    assert "restart-svc" not in executor.calls


def test_dry_run_does_not_execute_remediation():
    executor = MockExecutor(responses={"check-svc": 1})
    reports = run_once(_config(), executor, apply=False)
    assert reports[0].healthy is False
    assert reports[0].remediated is False
    assert "DRY-RUN" in reports[0].remediation_detail
    assert "restart-svc" not in executor.calls


def test_apply_runs_remediation():
    executor = MockExecutor(responses={"check-svc": 1, "restart-svc": 0})
    state: dict = {}
    reports = run_once(_config(), executor, apply=True, state=state)
    assert reports[0].remediated is True
    assert "restart-svc" in executor.calls
    assert state["svc"]["attempts"] == 1


def test_max_attempts_is_enforced():
    executor = MockExecutor(responses={"check-svc": 1, "restart-svc": 1})  # remediation keeps failing
    state: dict = {}
    config = _config(max_attempts=2, cooldown=0.0)
    for _ in range(4):
        run_once(config, executor, apply=True, state=state)
    assert executor.calls.count("restart-svc") == 2
    assert state["svc"]["attempts"] == 2


def test_cooldown_skips_rapid_retries():
    executor = MockExecutor(responses={"check-svc": 1, "restart-svc": 0})
    state: dict = {}
    clock = {"t": 1000.0}

    def now() -> float:
        return clock["t"]

    config = _config(max_attempts=5, cooldown=30.0)
    run_once(config, executor, apply=True, state=state, now=now)   # attempt 1 at t=1000
    run_once(config, executor, apply=True, state=state, now=now)   # still t=1000 -> cooldown
    assert executor.calls.count("restart-svc") == 1

    clock["t"] = 1031.0                                            # past the cooldown
    run_once(config, executor, apply=True, state=state, now=now)
    assert executor.calls.count("restart-svc") == 2
