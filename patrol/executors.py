"""Command executors. Config is operator-authored and trusted."""

from __future__ import annotations

import subprocess
from typing import Protocol

from .models import ExecResult


class Executor(Protocol):
    def run(self, command: str) -> ExecResult: ...


class LocalExecutor:
    """Runs commands in the local shell."""

    def __init__(self, timeout: float = 30.0) -> None:
        self.timeout = timeout

    def run(self, command: str) -> ExecResult:
        try:
            proc = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
        except subprocess.TimeoutExpired:
            return ExecResult(exit_code=124, stderr="command timed out")
        return ExecResult(exit_code=proc.returncode, stdout=proc.stdout, stderr=proc.stderr)


class MockExecutor:
    """Scripted executor for tests and offline demos.

    ``responses`` maps a substring to the exit code returned when a command
    contains it; every command is recorded in ``calls``.
    """

    def __init__(self, responses: dict[str, int] | None = None, default_exit: int = 0) -> None:
        self.responses = responses or {}
        self.default_exit = default_exit
        self.calls: list[str] = []

    def run(self, command: str) -> ExecResult:
        self.calls.append(command)
        for needle, code in self.responses.items():
            if needle in command:
                return ExecResult(exit_code=code)
        return ExecResult(exit_code=self.default_exit)
