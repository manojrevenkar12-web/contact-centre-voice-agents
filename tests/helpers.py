from __future__ import annotations

from voiceagents.lab.designs import automatable
from voiceagents.lab.training import classifier, guardrail
from voiceagents.platform.bank import Bank
from voiceagents.platform.dialogue import Agent, AgentSettings
from voiceagents.platform.knowledge import articles

REG = "+31612345678"


class StubModel:
    """Deterministic model: picks the first candidate it is told to, drafts the article's sentences in order."""

    def __init__(self, intent: str | None = None, risky: list[str] | None = None) -> None:
        self.intent = intent
        self.risky = risky or []

    def pick_intent(self, text: str, candidates: list[str], turn: int) -> str | None:
        return self.intent if self.intent in candidates else None

    def draft(self, doc: str, lang: str, turn: int, n: int | None = None) -> list[str]:
        sents = list(articles()[doc].sentences[lang])
        out = (self.risky + sents)[: n or 3]
        return out


def agent(
    scope: frozenset[str] | None = None, number: str = REG, has_app: bool = True, model: StubModel | None = None, **kw: object
) -> Agent:
    bank = Bank()
    bank.open("c1", REG, has_app=has_app, dob="12 mei 1984")
    cfg = AgentSettings("test", scope if scope is not None else automatable(), **kw)  # type: ignore[arg-type]
    return Agent(cfg, classifier(), guardrail(), model or StubModel(), bank, "c1", number, luck=("test",))
