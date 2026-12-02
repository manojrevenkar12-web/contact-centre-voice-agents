"""Same luck for every design: a generator keyed by what is being drawn, never by the order of draws."""

from __future__ import annotations

import hashlib

import numpy as np


def rng(*keys: object) -> np.random.Generator:
    digest = hashlib.blake2b("|".join(map(str, keys)).encode(), digest_size=8).digest()
    return np.random.default_rng(int.from_bytes(digest, "little"))


def chance(p: float, *keys: object) -> bool:
    return bool(rng(*keys).random() < p)
