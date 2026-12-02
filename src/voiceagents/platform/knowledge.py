"""Knowledge base. The agent answers from the article for the recognised intent. The facts of an article are the numbers it states;
the guardrail rejects any drafted number that is not among them."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cache

from voiceagents.core import settings


@dataclass(frozen=True)
class Article:
    key: str
    sentences: dict[str, tuple[str, ...]]
    timing: int

    def facts(self) -> set[str]:
        nums: set[str] = set()
        for lang in self.sentences.values():
            for s in lang:
                nums.update(re.findall(r"\d+", s))
        return nums


@cache
def articles() -> dict[str, Article]:
    raw = settings.load("knowledge")
    return {k: Article(k, {"nl": tuple(v["nl"]), "en": tuple(v["en"])}, int(v["timing"])) for k, v in raw.items()}
