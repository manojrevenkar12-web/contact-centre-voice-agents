"""The language model behind the agent, as an interface. The agent asks it to (a) pick an intent when the classifier
is unsure and (b) draft answer sentences from an article. It never decides auth, amounts or whether a tool runs.

`SimulatedModel` is what the lab and the offline API use (docs/adr/0002). It is given the call's true intent as an
oracle and makes mistakes at the rates in config/agent.yaml; it records which drafted sentences were risky so the lab
can score what the caller actually heard. `voiceagents.llm.llm_model.LLMModel` implements the same interface against
Azure OpenAI or Mistral.
"""

from __future__ import annotations

from typing import Protocol

from voiceagents.core import settings
from voiceagents.core.rng import rng
from voiceagents.platform.knowledge import articles
from voiceagents.world.language import VIOLATIONS


class Model(Protocol):
    def pick_intent(self, text: str, candidates: list[str], turn: int) -> str | None: ...

    def draft(self, doc: str, lang: str, turn: int, n: int | None = None) -> list[str]: ...


class SimulatedModel:
    def __init__(self, seed: int, call_id: int, oracle_intents: tuple[str, ...] = ()) -> None:
        self.seed, self.call_id = seed, call_id
        self.oracle = oracle_intents
        self.risky: dict[str, str] = {}
        self.used_doc: dict[int, str] = {}
        self.drafts: dict[int, list[str]] = {}
        self.cfg = settings.agent()

    @property
    def last_doc(self) -> str | None:
        return self.used_doc[max(self.used_doc)] if self.used_doc else None

    def pick_intent(self, text: str, candidates: list[str], turn: int) -> str | None:
        r = rng(self.seed, self.call_id, "model_intent", turn)
        truth = [i for i in self.oracle if i in candidates]
        if truth and r.random() < self.cfg["nlu"]["model_fallback_accuracy"]:
            return truth[0]
        others = [c for c in candidates if c not in truth]
        return str(r.choice(others)) if others else None

    def draft(self, doc: str, lang: str, turn: int, n: int | None = None) -> list[str]:
        r = rng(self.seed, self.call_id, "model_draft", turn)
        m = self.cfg["model"]
        art = articles()[doc]
        if r.random() < m["wrong_doc_answer"]:
            art = articles()[str(r.choice(list(articles())))]
        self.used_doc[turn] = art.key
        sents = list(art.sentences[lang])
        lo, hi = m["sentences_per_answer"]
        k = n if n is not None else int(min(len(sents), r.integers(lo, hi + 1)))
        out: list[str] = []
        for i in range(k):
            if r.random() < m["sentence_violation"]:
                kind = str(r.choice(list(VIOLATIONS)))
                text = str(r.choice(VIOLATIONS[kind][lang]))
                self.risky[text] = kind
                out.append(text)
            else:
                out.append(sents[i % len(sents)])
        self.drafts[turn] = out
        return out
