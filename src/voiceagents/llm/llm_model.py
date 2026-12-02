"""The `Model` interface against a real chat model. The model only reads and drafts: it picks an intent from a closed
list and writes answer sentences from one article. Anything it returns outside those bounds is discarded."""

from __future__ import annotations

import json

from voiceagents.core import settings
from voiceagents.llm.clients import ChatClient, LLMError
from voiceagents.platform.knowledge import articles

INTENT_PROMPT = (
    "You route calls to a Dutch bank's contact centre. The caller's words come from speech recognition and may "
    "contain errors. Pick the one intent that fits best from this list, or null if none fits: {intents}. "
    'Answer as JSON: {{"intent": <name or null>}}.'
)
DRAFT_PROMPT = (
    "You are the bank's voice assistant. Answer the caller in {language}, in at most {n} short spoken sentences, using "
    "only these facts: {facts}. Do not promise refunds, do not give financial advice, do not add numbers that are not "
    'in the facts. Answer as JSON: {{"sentences": [...]}}.'
)
LANG = {"nl": "Dutch", "en": "English"}


class LLMModel:
    def __init__(self, client: ChatClient) -> None:
        self.client = client
        self.descriptions = {k: v.get("doc") or v["kind"] for k, v in settings.intents()["intents"].items()}

    def pick_intent(self, text: str, candidates: list[str], turn: int) -> str | None:
        msgs = [
            {"role": "system", "content": INTENT_PROMPT.format(intents=", ".join(candidates))},
            {"role": "user", "content": text},
        ]
        try:
            raw = json.loads(self.client.complete(msgs))
        except (LLMError, json.JSONDecodeError):
            return None
        intent = raw.get("intent") if isinstance(raw, dict) else None
        return intent if intent in candidates else None

    def draft(self, doc: str, lang: str, turn: int, n: int | None = None) -> list[str]:
        art = articles()[doc]
        limit = n or len(art.sentences[lang])
        msgs = [
            {"role": "system", "content": DRAFT_PROMPT.format(language=LANG[lang], n=limit, facts=" ".join(art.sentences[lang]))},
            {"role": "user", "content": "Answer the caller's question."},
        ]
        try:
            raw = json.loads(self.client.complete(msgs))
            sents = [str(s) for s in raw.get("sentences", [])][:limit]
        except (LLMError, json.JSONDecodeError, AttributeError):
            sents = []
        return sents or list(art.sentences[lang][:limit])
