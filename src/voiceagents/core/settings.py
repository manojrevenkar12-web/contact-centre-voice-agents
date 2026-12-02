"""Loads config/*.yaml once. Every tunable lives there (AGENTS.md, invariant 6)."""

from __future__ import annotations

import hashlib
import os
from functools import cache
from pathlib import Path
from typing import Any

import yaml


def _root() -> Path:
    """The repository (or image) folder that holds config/ and results/: VOICEAGENTS_ROOT, the source checkout, or the
    working directory when the package is installed into site-packages (as in the Docker image)."""
    env = os.environ.get("VOICEAGENTS_ROOT")
    if env:
        return Path(env)
    checkout = Path(__file__).resolve().parents[3]
    return checkout if (checkout / "config").is_dir() else Path.cwd()


ROOT = _root()
CONFIG = ROOT / "config"


@cache
def load(name: str) -> dict[str, Any]:
    with (CONFIG / f"{name}.yaml").open(encoding="utf-8") as f:
        data: dict[str, Any] = yaml.safe_load(f)
    return data


def world() -> dict[str, Any]:
    return load("world")


def intents() -> dict[str, Any]:
    return load("intents")


def agent() -> dict[str, Any]:
    return load("agent")


def lab() -> dict[str, Any]:
    return load("lab")


def config_hash() -> str:
    h = hashlib.sha256()
    for p in sorted(CONFIG.glob("*.yaml")):
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()[:12]
