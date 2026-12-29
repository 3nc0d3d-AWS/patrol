"""Health checks: command (via executor), http, and tcp port."""

from __future__ import annotations

import socket
import urllib.error
import urllib.request

from .executors import Executor
from .models import CheckType, Target


def _http_status(url: str, timeout: float) -> int:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310 - url is operator-provided
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except (urllib.error.URLError, OSError, ValueError):
        return 0


def _port_open(host: str, port: int, timeout: float) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def run_check(target: Target, executor: Executor) -> tuple[bool, str]:
    """Return (healthy, human-readable detail) for a target's check."""
    check = target.check
    if check.type is CheckType.command:
        result = executor.run(check.command)
        return result.exit_code == check.expect_exit, f"exit {result.exit_code}"
    if check.type is CheckType.http:
        status = _http_status(check.url, check.timeout)
        return status == check.expect_status, f"http {status}"
    # port
    is_open = _port_open(check.host, check.port, check.timeout)
    return is_open, "port open" if is_open else "port closed"
