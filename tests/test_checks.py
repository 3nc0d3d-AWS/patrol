"""Checks: command (mock executor) and port (real local socket)."""

from __future__ import annotations

import socket

from patrol.checks import _port_open, run_check
from patrol.executors import MockExecutor
from patrol.models import Check, CheckType, Target


def test_command_check_healthy():
    target = Target(name="t", check=Check(type=CheckType.command, command="check-x"))
    executor = MockExecutor(responses={"check-x": 0})
    healthy, detail = run_check(target, executor)
    assert healthy is True
    assert "exit 0" in detail


def test_command_check_unhealthy():
    target = Target(name="t", check=Check(type=CheckType.command, command="check-x"))
    executor = MockExecutor(responses={"check-x": 1})
    healthy, _ = run_check(target, executor)
    assert healthy is False


def test_port_open_then_closed():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen()
    port = server.getsockname()[1]
    try:
        assert _port_open("127.0.0.1", port, 1.0) is True
    finally:
        server.close()
    # Port is released; a connection should now be refused.
    assert _port_open("127.0.0.1", port, 0.5) is False
