"""Config loading and validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from patrol.config import load_config
from patrol.models import Check, CheckType, Config

EXAMPLE = """
interval: 15
targets:
  - name: web
    check: {type: http, url: "http://localhost:9/", expect_status: 200}
    remediation: {command: "echo restart", max_attempts: 2, cooldown_seconds: 5}
  - name: disk
    check: {type: command, command: "true"}
"""


def test_load_config(tmp_path):
    path = tmp_path / "patrol.yaml"
    path.write_text(EXAMPLE)
    cfg = load_config(str(path))
    assert isinstance(cfg, Config)
    assert cfg.interval == 15
    assert len(cfg.targets) == 2
    assert cfg.targets[0].check.type is CheckType.http
    assert cfg.targets[0].remediation.max_attempts == 2
    assert cfg.targets[1].remediation is None


def test_missing_file_raises(tmp_path):
    with pytest.raises(OSError):
        load_config(str(tmp_path / "nope.yaml"))


def test_command_check_requires_command():
    with pytest.raises(ValidationError):
        Check(type=CheckType.command)


def test_bad_config_file_raises_valueerror(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text("targets:\n  - name: x\n    check: {type: http}\n")  # http with no url
    with pytest.raises(ValueError):
        load_config(str(path))
