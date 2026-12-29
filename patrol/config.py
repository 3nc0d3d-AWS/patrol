"""Load and validate a patrol YAML config."""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from pydantic import ValidationError

from .models import Config


def load_config(path: str | None = None) -> Config:
    path = path or os.environ.get("PATROL_CONFIG", "patrol.yaml")
    file = Path(path)
    if not file.exists():
        raise OSError(f"config not found: {path}")

    data = yaml.safe_load(file.read_text()) or {}
    try:
        return Config.model_validate(data)
    except ValidationError as exc:
        raise ValueError(f"invalid config: {exc}") from exc
