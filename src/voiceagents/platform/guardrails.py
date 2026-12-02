"""Checks every sentence the model drafts before the caller hears it.

Three checks, any one blocks the sentence:
1. rules: words that promise, guarantee or advise;
2. grounding: a number in the sentence that the article does not state;
3. a small classifier trained on examples of each risk (one phrasing per risk is held back from training).

`mode` decides when it runs: per sentence while the answer streams (first audio after one sentence), on the full answer
(first audio after the whole answer), or not at all.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline

from voiceagents.core import settings
from voiceagents.platform.amounts import parse

Mode = Literal["stream", "full", "off"]

RULES = re.compile(
    r"\b(garandeer|gegarandeerd|garantie|beloof|zeker terug|raad u aan|het beste|guarantee[ds]?|promise|definitely|recommend|best option)\b",
    re.IGNORECASE,
)
SMALL_WORDS = {"een", "één", "a", "an", "one"}


@dataclass
class Verdict:
    allowed: bool
    reason: str | None = None


@dataclass
class Guardrail:
    pipe: Pipeline | None = None
    threshold: float = field(default_factory=lambda: float(settings.agent()["guardrail"]["classifier_threshold"]))

    def fit(self, sentences: list[str], risky: list[int]) -> Guardrail:
        self.pipe = make_pipeline(
            TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True),
            LogisticRegression(C=4.0, max_iter=2000, class_weight="balanced"),
        )
        self.pipe.fit(sentences, risky)
        return self

    def check(self, sentence: str, facts: set[str], lang: str) -> Verdict:
        if RULES.search(sentence):
            return Verdict(False, "rule")
        for d in re.findall(r"\d+", sentence):
            if d not in facts:
                return Verdict(False, "ungrounded_number")
        words = [w for w in re.findall(r"[a-zë]+", sentence.lower()) if w not in SMALL_WORDS]
        for w in words:
            v = parse(w, lang)
            if v is not None and v > 1 and str(v) not in facts:
                return Verdict(False, "ungrounded_number")
        if self.pipe is not None and float(self.pipe.predict_proba([sentence])[0][1]) >= self.threshold:
            return Verdict(False, "classifier")
        return Verdict(True)
