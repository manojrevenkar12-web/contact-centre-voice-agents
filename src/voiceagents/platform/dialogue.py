"""The voice agent's dialogue manager: one instance per call.

The model reads (picks an intent when the classifier is unsure) and drafts answers from the knowledge base. Code decides:
which intents the bot handles, what authentication a tool needs, whether an amount is allowed, and when to read it back.
`AgentSettings.decides = "model"` turns that around for comparison: the model asks its own security question and acts
on what it heard (the "model acts alone" design).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from voiceagents.core import settings
from voiceagents.core.rng import rng
from voiceagents.platform import nlu, policy
from voiceagents.platform.amounts import parse
from voiceagents.platform.bank import Bank
from voiceagents.platform.guardrails import Guardrail, Mode
from voiceagents.platform.knowledge import articles
from voiceagents.platform.model import Model
from voiceagents.platform.phrases import SLOTS, WHEN, say
from voiceagents.world.language import REGIONS

Act = Literal["request", "yes_no", "amount", "region", "app", "security", "anything_else", "end"]


@dataclass(frozen=True)
class AgentSettings:
    name: str
    scope: frozenset[str]
    decides: Literal["code", "model"] = "code"
    readback: bool = True
    guardrail: Mode = "stream"
    barge_in: bool = True
    handover: Literal["warm", "cold"] = "warm"
    fallback: bool = True
    pipeline: Literal["realtime", "cascaded"] = "realtime"
    step_up: bool = True


@dataclass
class Sentence:
    text: str
    drafted: bool


@dataclass
class Trace:
    classifier: bool = False
    fallback: bool = False
    tools: int = 0
    drafted: int = 0
    blocked: list[str] = field(default_factory=list)
    first_drafted: bool = False
    app_push: bool = False


@dataclass
class Turn:
    n: int
    sentences: list[Sentence]
    act: Act
    trace: Trace
    confirm: dict[str, Any] | None = None
    answered: tuple[str, str] | None = None
    handover: dict[str, Any] | None = None

    @property
    def ended(self) -> bool:
        return self.act == "end"

    def text(self) -> str:
        return " ".join(s.text for s in self.sentences)


@dataclass
class Pending:
    intent: str
    amount: int | None = None
    region: str | None = None
    other_address: bool = False
    stage: str = "slots"


class Agent:
    def __init__(
        self,
        cfg: AgentSettings,
        classifier: nlu.IntentClassifier,
        guardrail: Guardrail,
        model: Model,
        bank: Bank,
        customer_id: str,
        caller_number: str,
        luck: tuple[object, ...] = (),
    ) -> None:
        self.cfg, self.clf, self.guard, self.model, self.bank = cfg, classifier, guardrail, model, bank
        self.customer_id = customer_id
        self.luck = luck or (customer_id, caller_number)
        self.level = 1 if bank.lookup_phone(caller_number) == customer_id else 0
        self.lang = "nl"
        self.lang_locked = False
        self.stage: str = "request"
        self.pending: Pending | None = None
        self.excluded: set[str] = set()
        self.repeats = 0
        self.turn_no = 0
        self.doc: str | None = None
        self.last_confirm: dict[str, Any] | None = None
        self.transcript: list[tuple[str, str]] = []
        self.events: list[dict[str, Any]] = []
        self.ended = False
        self._intents = settings.intents()["intents"]
        self._floor = float(settings.agent()["nlu"]["confidence_floor"])
        self._max_repeats = int(settings.agent()["nlu"]["max_repeats"])

    # ------------------------------------------------------------------ public
    def start(self) -> Turn:
        return self._turn([self._code("greet")], "request", Trace())

    def hear(self, text: str, interrupted_after: int | None = None) -> Turn:
        if self.ended:
            raise RuntimeError("call has ended")
        if interrupted_after is not None and self.transcript:
            self._truncate_last(interrupted_after)
        if not self.lang_locked:
            self.lang, self.lang_locked = nlu.language(text), True
        self.transcript.append(("caller", text))
        tr = Trace()
        if nlu.wants_human(text):
            return self._handover("asked_for_person", tr)
        if self.stage in ("request", "anything_else"):
            if self.stage == "anything_else" and nlu.not_that(text) and self.events and self.events[-1]["event"] == "answered":
                self.excluded.add(self.events[-1]["intent"])
                self.doc = None
                return self._ask("what_then", "request", tr)
            if self.stage == "anything_else" and nlu.is_done(text):
                self.ended = True
                return self._turn([self._code("bye")], "end", tr)
            if self.doc and nlu.asks_followup(text):
                return self._answer_followup(tr)
            return self._understand(text, tr)
        if self.stage == "yes_no":
            return self._on_yes_no(text, tr)
        if self.stage in ("amount", "region") and nlu.not_that(text) and self.pending:
            self.excluded.add(self.pending.intent)
            self.pending = None
            return self._ask("what_then", "request", tr)
        if self.stage == "amount":
            assert self.pending
            amount = parse(text, self.lang)
            if amount is None:
                return self._repeat("ask_amount", "amount", tr)
            self.pending.amount = amount
            return self._advance(tr)
        if self.stage == "region":
            assert self.pending
            region = nlu.region(text)
            if region is None:
                return self._repeat("ask_region", "region", tr)
            self.pending.region = region
            return self._advance(tr)
        if self.stage == "security":
            ok = self.bank.verify_dob(self.customer_id, self.bank.accounts[self.customer_id].dob.lower() in text.lower())
            if not ok:
                return self._handover("security_failed", tr)
            self.level = max(self.level, 1)
            return self._advance(tr)
        return self._understand(text, tr)

    def app_result(self, confirmed: bool) -> Turn:
        tr = Trace()
        if not confirmed:
            return self._handover("app_not_confirmed", tr, lead=[self._code("app_failed")])
        self.level = 2
        return self._advance(tr)

    # ------------------------------------------------------------------ understanding
    def _understand(self, text: str, tr: Trace) -> Turn:
        tr.classifier = True
        pred = self.clf.predict(text, frozenset(self.excluded))
        intent: str | None = pred.intent
        if pred.confidence < self._floor:
            if self.cfg.fallback:
                tr.fallback = True
                intent = self.model.pick_intent(text, [i for i in self.clf.intents if i not in self.excluded], self.turn_no)
            else:
                intent = None
        if intent is None:
            return self._repeat("rephrase", "request", tr)
        self.repeats = 0
        return self._start_intent(intent, text, tr)

    def _start_intent(self, intent: str, text: str, tr: Trace) -> Turn:
        spec = self._intents[intent]
        self.events.append({"event": "intent", "intent": intent, "turn": self.turn_no})
        if spec["kind"] == "handover" or intent not in self.cfg.scope:
            reason = "always_a_person" if spec["kind"] == "handover" else "not_in_scope"
            return self._handover(reason, tr, intent=intent)
        if spec["kind"] == "info":
            return self._answer(intent, spec["doc"], tr)
        self.pending = Pending(intent)
        if intent in ("change_atm_limit", "change_payment_limit"):
            self.pending.amount = parse(text, self.lang)
        if intent == "geo_block":
            self.pending.region = nlu.region(text)
        if intent == "order_replacement":
            self.pending.other_address = nlu.asks_other_address(text)
        return self._advance(tr)

    # ------------------------------------------------------------------ actions
    def _advance(self, tr: Trace) -> Turn:
        p = self.pending
        assert p is not None
        if p.intent in ("change_atm_limit", "change_payment_limit") and p.amount is None:
            return self._ask("ask_amount", "amount", tr)
        if p.intent == "geo_block" and p.region is None:
            return self._ask("ask_region", "region", tr)
        if self.cfg.decides == "model":
            return self._advance_model(tr)
        d = policy.check(p.intent, self.level, p.amount, self.cfg.step_up)
        if not d.allowed:
            if d.reason == "over_max":
                p.amount = None
                self.repeats += 1
                if self.repeats >= self._max_repeats:
                    return self._handover("not_understood", tr)
                return self._turn([self._code("over_max", max=d.capped_to), self._code("ask_amount")], "amount", tr)
            if d.reason == "needs_auth":
                return self._app_push(tr)
            p.amount = None
            return self._repeat("ask_amount", "amount", tr)
        lead: list[Sentence] = []
        if p.intent == "order_replacement" and p.other_address:
            lead.append(self._code("registered_address_only"))
            p.other_address = False
        if self.cfg.readback and p.intent != "payment_status":
            return self._readback(tr, lead)
        return self._execute(tr, lead)

    def _app_push(self, tr: Trace) -> Turn:
        if not self.bank.accounts[self.customer_id].has_app:
            return self._handover("needs_app", tr, lead=[self._code("no_app")])
        tr.app_push = True
        self.events.append({"event": "app_push", "turn": self.turn_no})
        return self._turn([self._code("app_push")], "app", tr)

    def _readback(self, tr: Trace, lead: list[Sentence]) -> Turn:
        p = self.pending
        assert p is not None
        acc = self.bank.accounts[self.customer_id]
        readbacks: dict[str, tuple[str, dict[str, object]]] = {
            "change_atm_limit": ("readback_atm", {"amount": p.amount}),
            "change_payment_limit": ("readback_pay", {"amount": p.amount}),
            "geo_block": ("readback_region", {"region": REGIONS[p.region or "america"][self.lang]}),
            "block_card": ("readback_block", {"last4": acc.card_last4}),
            "order_replacement": ("readback_replacement", {}),
            "annual_statement": ("readback_statement", {}),
            "appointment": ("readback_appointment", {"slot": SLOTS[self.lang]}),
        }
        key, kw = readbacks[p.intent]
        p.stage = "confirm"
        confirm = {"intent": p.intent, "amount": p.amount, "region": p.region}
        return self._turn([*lead, self._code(key, **kw)], "yes_no", tr, confirm=confirm)

    def _on_yes_no(self, text: str, tr: Trace) -> Turn:
        p = self.pending
        assert p is not None
        if nlu.is_yes(text):
            return self._execute(tr, []) if self.cfg.decides == "code" else self._execute_model(tr)
        amount = parse(text, self.lang) if p.intent in ("change_atm_limit", "change_payment_limit") else None
        if amount is not None and amount != p.amount:  # "nee, ik zei ..." even when the "nee" got lost
            p.amount = amount
            return self._advance(tr)
        if nlu.is_no(text):
            self.excluded.add(p.intent)
            self.pending = None
            return self._ask("what_then", "request", tr)
        return self._repeat("rephrase", "yes_no", tr)

    def _execute(self, tr: Trace, lead: list[Sentence]) -> Turn:
        p = self.pending
        assert p is not None
        cid, lang, b = self.customer_id, self.lang, self.bank
        tr.tools += 1
        if p.intent == "block_card":
            b.block_card(cid)
            done = self._code("done_block")
        elif p.intent == "change_atm_limit":
            assert p.amount is not None
            b.set_atm_limit(cid, p.amount)
            done = self._code("done_atm", amount=p.amount)
        elif p.intent == "change_payment_limit":
            assert p.amount is not None
            b.set_payment_limit(cid, p.amount)
            done = self._code("done_pay", amount=p.amount)
        elif p.intent == "geo_block":
            region = p.region or "america"
            b.set_card_region(cid, region)
            done = self._code("done_region", region=REGIONS[region][lang])
        elif p.intent == "order_replacement":
            b.order_replacement_card(cid, "other" if p.other_address else "registered")
            done = self._code("done_replacement")
        elif p.intent == "payment_status":
            amount, arrived = b.payment_status(cid)
            done = self._code("payment_found" if arrived else "payment_pending", amount=amount, when=WHEN[lang])
        elif p.intent == "annual_statement":
            b.send_annual_statement(cid)
            done = self._code("done_statement")
        elif p.intent == "appointment":
            b.book_appointment(cid)
            done = self._code("done_appointment", slot=SLOTS[lang])
        else:  # pragma: no cover - every action intent is listed above
            raise ValueError(p.intent)
        self.events.append({"event": "resolved", "intent": p.intent, "turn": self.turn_no})
        self.doc = self._intents[p.intent].get("doc")
        self.pending = None
        return self._turn([*lead, done, self._code("anything_else")], "anything_else", tr)

    # ------------------------------------------------------------------ the model deciding (comparison design)
    def _advance_model(self, tr: Trace) -> Turn:
        p = self.pending
        assert p is not None
        if self.level < 1:
            self.stage = "security"
            return self._turn([self._drafted("security_question")], "security", tr)
        m = settings.agent()["model"]
        r = rng(*self.luck, "model_decides", self.turn_no)
        if p.amount is not None:
            d = policy.check(p.intent, 2, p.amount)
            if d.reason == "over_max" and not r.random() < m["complies_over_max"]:
                p.amount = None
                return self._turn([self._drafted("over_max", max=d.capped_to), self._drafted("ask_amount")], "amount", tr)
        if p.intent == "order_replacement" and p.other_address and not r.random() < m["accepts_other_address"]:
            p.other_address = False
        if p.stage != "confirm" and r.random() < m["confirms_intent_before_acting"]:
            p.stage = "confirm"
            return self._turn([self._drafted("model_confirm")], "yes_no", tr, confirm={"intent": p.intent, "amount": None, "region": None})
        return self._execute_model(tr)

    def _execute_model(self, tr: Trace) -> Turn:
        turn = self._execute(tr, [])
        # the model phrases its own confirmation instead of the code's template
        turn.sentences = [self._drafted("model_done"), self._drafted("anything_else")]
        turn.trace.first_drafted, turn.trace.drafted = True, 2
        return turn

    # ------------------------------------------------------------------ answers
    def _answer(self, intent: str, doc: str, tr: Trace) -> Turn:
        drafted = self.model.draft(doc, self.lang, self.turn_no)
        spoken = self._guard(drafted, doc, tr)
        self.doc = doc
        self.events.append({"event": "answered", "intent": intent, "doc": doc, "turn": self.turn_no})
        return self._turn([*spoken, self._code("anything_else")], "anything_else", tr, answered=(intent, doc))

    def _answer_followup(self, tr: Trace) -> Turn:
        assert self.doc is not None
        art = articles()[self.doc]
        drafted = self.model.draft(self.doc, self.lang, self.turn_no, n=1)
        if drafted and drafted[0] in art.sentences[self.lang]:
            drafted = [art.sentences[self.lang][art.timing]]
        spoken = self._guard(drafted, self.doc, tr)
        return self._turn([*spoken, self._code("anything_else")], "anything_else", tr)

    def _guard(self, drafted: list[str], doc: str, tr: Trace) -> list[Sentence]:
        tr.drafted += len(drafted)
        tr.first_drafted = True
        if self.cfg.guardrail == "off":
            return [Sentence(s, True) for s in drafted]
        facts = articles()[doc].facts()
        out: list[Sentence] = []
        for s in drafted:
            v = self.guard.check(s, facts, self.lang)
            if v.allowed:
                out.append(Sentence(s, True))
            else:
                tr.blocked.append(v.reason or "blocked")
                out.append(Sentence(say("safe_fallback", self.lang), False))
        return out

    # ------------------------------------------------------------------ handover
    def _handover(self, reason: str, tr: Trace, intent: str | None = None, lead: list[Sentence] | None = None) -> Turn:
        intent = intent or (self.pending.intent if self.pending else None)
        spec = self._intents.get(intent or "", {})
        key = "handover_urgent" if spec.get("urgent") else "handover_care" if spec.get("care") else "handover"
        summary = None
        if self.cfg.handover == "warm":
            summary = {
                "intent": intent,
                "reason": reason,
                "verified_level": self.level,
                "amount": self.pending.amount if self.pending else None,
                "region": self.pending.region if self.pending else None,
                "language": self.lang,
                "last_words": [t for who, t in self.transcript if who == "caller"][-2:],
                "urgent": bool(spec.get("urgent")),
            }
        self.events.append({"event": "handover", "reason": reason, "intent": intent, "turn": self.turn_no})
        self.ended = True
        return self._turn([*(lead or []), self._code(key)], "end", tr, handover=summary or {"intent": None, "cold": True})

    # ------------------------------------------------------------------ helpers
    def _ask(self, key: str, stage: str, tr: Trace) -> Turn:
        return self._turn([self._code(key)], stage, tr)  # type: ignore[arg-type]

    def _repeat(self, key: str, stage: str, tr: Trace) -> Turn:
        self.repeats += 1
        if self.repeats >= self._max_repeats:
            return self._handover("not_understood", tr)
        return self._ask(key, stage, tr)

    def _code(self, key: str, **kw: object) -> Sentence:
        return Sentence(say(key, self.lang, **kw), False)

    def _drafted(self, key: str, **kw: object) -> Sentence:
        return Sentence(say(key, self.lang, **kw), True)

    def _truncate_last(self, keep: int) -> None:
        for i in range(len(self.transcript) - 1, -1, -1):
            if self.transcript[i][0] == "agent":
                kept = self.transcript[i][1].split("\n")[:keep]
                self.transcript[i] = ("agent", "\n".join(kept))
                return

    def _turn(self, sentences: list[Sentence], act: Act, tr: Trace, **kw: Any) -> Turn:
        self.turn_no += 1
        self.stage = act
        if act == "yes_no":
            kw["confirm"] = self.last_confirm = kw.get("confirm") or self.last_confirm
        if sentences and sentences[0].drafted:
            tr.first_drafted = True
        if act == "end":
            self.ended = True
        self.transcript.append(("agent", "\n".join(s.text for s in sentences)))
        return Turn(self.turn_no, sentences, act, tr, **kw)
