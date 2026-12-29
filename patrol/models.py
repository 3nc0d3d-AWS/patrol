"""Config models (pydantic) and runtime result types (dataclasses)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class CheckType(str, Enum):
    command = "command"
    http = "http"
    port = "port"


class Check(BaseModel):
    type: CheckType
    command: str | None = None
    url: str | None = None
    host: str | None = None
    port: int | None = None
    expect_exit: int = 0
    expect_status: int = 200
    timeout: float = 5.0

    @model_validator(mode="after")
    def _require_fields_for_type(self) -> Check:
        if self.type is CheckType.command and not self.command:
            raise ValueError("a 'command' check requires a 'command'")
        if self.type is CheckType.http and not self.url:
            raise ValueError("an 'http' check requires a 'url'")
        if self.type is CheckType.port and (not self.host or not self.port):
            raise ValueError("a 'port' check requires 'host' and 'port'")
        return self


class Remediation(BaseModel):
    command: str
    max_attempts: int = Field(default=3, ge=1)
    cooldown_seconds: float = Field(default=60.0, ge=0)


class Target(BaseModel):
    name: str
    check: Check
    remediation: Remediation | None = None


class Config(BaseModel):
    interval: float = Field(default=30.0, gt=0)
    targets: list[Target] = Field(default_factory=list)


@dataclass
class ExecResult:
    exit_code: int
    stdout: str = ""
    stderr: str = ""


@dataclass
class TargetReport:
    name: str
    healthy: bool
    detail: str
    remediated: bool = False
    remediation_detail: str | None = None
