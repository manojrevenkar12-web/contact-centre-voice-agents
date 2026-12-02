"""Loads config/*.yaml once. Every tunable lives there (AGENTS.md, invariant 6)."""

from __future__ import annotations

import hashlib
from functools import cache
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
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
