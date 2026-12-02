"""Understanding the caller: intent classifier (char n-grams, robust to recogniser noise), plus small lexicons for
yes/no, asking for a person, follow-up questions, other addresses and continents."""

from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline


@dataclass(frozen=True)
class Prediction:
    intent: str
    confidence: float


class IntentClassifier:
    def __init__(self) -> None:
        self.pipe: Pipeline = make_pipeline(
            TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=2),
            LogisticRegression(C=8.0, max_iter=2000),
        )
        self._cache: dict[str, Prediction] = {}

    def fit(self, texts: list[str], labels: list[str]) -> IntentClassifier:
        self.pipe.fit(texts, labels)
        self._cache.clear()
        return self

    @property
    def intents(self) -> list[str]:
        return [str(c) for c in self.pipe.classes_]

    def predict(self, text: str, exclude: frozenset[str] = frozenset()) -> Prediction:
        key = text + "|" + ",".join(sorted(exclude))
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        proba = self.pipe.predict_proba([text])[0]
        classes = self.pipe.classes_
        for i, c in enumerate(classes):
            if c in exclude:
                proba[i] = 0.0
        total = float(proba.sum()) or 1.0
        i = int(np.argmax(proba))
        out = Prediction(str(classes[i]), float(proba[i]) / total)
        self._cache[key] = out
        return out


def _has(text: str, words: tuple[str, ...]) -> bool:
    t = f" {text.lower()} "
    return any(f" {w} " in t or (" " in w and w in t) for w in words)


YES = ("ja", "jazeker", "klopt", "yes", "yeah", "correct", "right")
NO = ("nee", "no", "niet", "not")
HUMAN = ("medewerker", "iemand aan de lijn", "een mens", "speak to a person", "talk to someone", "a human", "real person")
FOLLOWUP = ("hoe lang", "how long")
ADDRESS = ("ander adres", "different address", "ergens anders", "somewhere else")
EN_MARKERS = ("the", "my", "i", "is", "can", "you", "it", "to", "please", "what", "how")
NL_MARKERS = ("de", "het", "mijn", "ik", "is", "kan", "u", "een", "wat", "hoe", "naar")
CONTINENTS = {
    "south_america": ("zuid-amerika", "zuid amerika", "south america"),
    "america": ("amerika", "america", "vs", "usa"),
    "asia": ("azië", "azie", "asia"),
    "africa": ("afrika", "africa"),
}


def is_no(text: str) -> bool:
    return _has(text, NO)


def is_yes(text: str) -> bool:
    return _has(text, YES) and not is_no(text)


NOT_THAT = ("bedoel ik niet", "not what i mean")
DONE = ("dank", "dat was het", "thank", "that's all", "that is all")


def not_that(text: str) -> bool:
    return _has(text, NOT_THAT)


def is_done(text: str) -> bool:
    """End of call: a closing phrase, or a short plain no ('nee', 'no thanks')."""
    return _has(text, DONE) or (is_no(text) and len(text.split()) <= 3)


def wants_human(text: str) -> bool:
    return _has(text, HUMAN)


def asks_followup(text: str) -> bool:
    return _has(text, FOLLOWUP)


def asks_other_address(text: str) -> bool:
    return _has(text, ADDRESS)


def language(text: str) -> str:
    words = re.findall(r"[a-zë']+", text.lower())
    en = sum(w in EN_MARKERS for w in words)
    nl = sum(w in NL_MARKERS for w in words)
    return "en" if en > nl else "nl"


def region(text: str) -> str | None:
    t = text.lower()
    for key, names in CONTINENTS.items():
        if any(n in t for n in names):
            return key
    return None
