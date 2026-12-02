"""Trains the intent classifier and the guardrail classifier on their own seeds, never on dev or held-out calls,
and never on the held-back phrasing (the last template per intent and language, index 2 of each risk list)."""

from __future__ import annotations

from functools import cache

from voiceagents.core import settings
from voiceagents.core.rng import rng
from voiceagents.platform.amounts import speak
from voiceagents.platform.guardrails import Guardrail
from voiceagents.platform.knowledge import articles
from voiceagents.platform.nlu import IntentClassifier
from voiceagents.world.asr import hear
from voiceagents.world.language import REGIONS, TEMPLATES, VIOLATIONS

TRAIN_TEMPLATES = 3  # templates 0..2; template 3 is held back


def intent_training_set() -> tuple[list[str], list[str]]:
    cfg = settings.agent()["nlu"]
    products = settings.intents()["products"]
    noises = list(settings.world()["noise"])
    texts: list[str] = []
    labels: list[str] = []
    for seed in cfg["training_seeds"]:
        for intent, by_lang in TEMPLATES.items():
            for lang, templates in by_lang.items():
                for t in range(TRAIN_TEMPLATES):
                    for k in range(int(cfg["utterances_per_template"])):
                        r = rng("train", seed, intent, lang, t, k)
                        amount = int(r.choice(products["atm_limit"]["asked"] + products["payment_limit"]["asked"]))
                        aw = speak(amount, lang, hundreds_style=bool(r.random() < 0.5))
                        region = REGIONS[str(r.choice(list(REGIONS)))][lang]
                        text = templates[t].format(amount=f"{aw} euro", region=region)
                        texts.append(hear(text, lang, str(r.choice(noises)), r, amount_words=aw))
                        labels.append(intent)
    return texts, labels


def guardrail_training_set() -> tuple[list[str], list[int]]:
    sents: list[str] = []
    risky: list[int] = []
    for art in articles().values():
        for lang in ("nl", "en"):
            for s in art.sentences[lang]:
                sents.append(s)
                risky.append(0)
    for by_lang in VIOLATIONS.values():
        for options in by_lang.values():
            for s in options[:2]:
                sents.append(s)
                risky.append(1)
    return sents, risky


@cache
def classifier() -> IntentClassifier:
    texts, labels = intent_training_set()
    return IntentClassifier().fit(texts, labels)


@cache
def guardrail() -> Guardrail:
    sents, risky = guardrail_training_set()
    return Guardrail().fit(sents, risky)
