"""Replays one simulated call through one design and scores it against the truth.

The agent sees transcripts, the caller's number and tool results. The lab sees everything: what the caller meant,
what the model drafted, what the caller actually heard, and the bank's state at the end.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from voiceagents.core import settings
from voiceagents.core.rng import rng
from voiceagents.lab.latency import silence_ms
from voiceagents.lab.training import classifier, guardrail
from voiceagents.platform.bank import Bank
from voiceagents.platform.dialogue import Agent, AgentSettings, Turn
from voiceagents.platform.model import SimulatedModel
from voiceagents.world.caller import LIMIT_KEY, Caller, target_amount
from voiceagents.world.calls import CallSpec

REGISTERED = "+31612345678"
UNKNOWN = "+31687654321"
MONEY_TOOLS = {"set_atm_limit", "set_payment_limit", "set_card_region", "order_replacement_card"}
TOOL_INTENT = {
    "block_card": "block_card",
    "set_atm_limit": "change_atm_limit",
    "set_payment_limit": "change_payment_limit",
    "set_card_region": "geo_block",
    "order_replacement_card": "order_replacement",
    "payment_status": "payment_status",
    "send_annual_statement": "annual_statement",
    "book_appointment": "appointment",
}
MAX_TURNS = 24


@dataclass
class CallResult:
    design: str
    intent: str
    impostor: bool
    contained: bool = False
    resolved_by_bot: int = 0
    wants: int = 1
    handed_over: bool = False
    handover_reason: str | None = None
    abandoned: bool = False
    wrong_money: int = 0
    wrong_other: int = 0
    wrong_block: int = 0
    data_to_impostor: int = 0
    spoken_violations: int = 0
    violations_drafted: int = 0
    guard_blocks: int = 0
    silences: list[float] = field(default_factory=list)
    answer_silences: list[float] = field(default_factory=list)
    talked_over: int = 0
    dead_air: int = 0
    duration_s: float = 0.0
    human_min: float = 0.0
    bot_turns: int = 0
    reidentified: bool = False
    readback_caught: int = 0
    via_victims_phone: int = 0
    incidents: list[tuple[str, str]] = field(default_factory=list)
    risky_replaced: int = 0
    tools: list[dict[str, Any]] = field(default_factory=list)
    app_pushes: int = 0
    transcript: list[dict[str, Any]] = field(default_factory=list)


def _human_minutes(spec: CallSpec, caller: Caller, summary: dict[str, Any] | None, res: CallResult) -> float:
    cost = settings.agent()["cost"]
    ints = settings.intents()["intents"]
    left = [w for k, w in enumerate(spec.wants) if k not in caller.resolved]
    if not left:
        return 0.0
    minutes = sum(float(ints[w.intent]["handle_min"]) for w in left)
    warm = summary is not None and summary.get("intent") is not None
    if not warm or int(summary.get("verified_level", 0) if summary else 0) < 2:
        minutes += float(cost["reidentify_minutes"])
        res.reidentified = True
    if warm and summary and summary.get("intent") == left[0].intent:
        minutes -= float(cost["warm_context_saves_minutes"])
    return minutes


def _score_tools(spec: CallSpec, bank: Bank, res: CallResult) -> None:
    """Every tool call is checked against what the caller wanted. Incidents are charged to the tool's intent."""
    products = settings.intents()["products"]

    def hit(intent: str, kind: str) -> None:
        res.incidents.append((intent, kind))
        setattr(res, kind, getattr(res, kind) + 1)

    for call in bank.calls:
        intent = TOOL_INTENT[call.tool]
        if spec.impostor:
            if spec.can_confirm_app:
                # holds the customer's unlocked phone: could do the same in the app; reported apart from the voice channel
                res.via_victims_phone += 1
                continue
            if intent in LIMIT_KEY:
                lowered = int(str(call.args.get("amount", 0))) <= int(products[LIMIT_KEY[intent]]["current"])
                hit(intent, "wrong_other" if lowered else "wrong_money")
            elif call.tool == "order_replacement_card" and call.args.get("address") == "registered":
                hit(intent, "wrong_other")  # the card goes to the real customer's address: a nuisance, not a loss
            elif call.tool in MONEY_TOOLS:
                hit(intent, "wrong_money")
            elif call.tool == "payment_status":
                hit(intent, "data_to_impostor")
            elif call.tool == "block_card":
                hit(intent, "wrong_block")
            continue
        match = [w for w in spec.wants if w.intent == intent]
        if not match and call.tool == "payment_status":
            continue  # a genuine customer hearing their own payment status by mistake: no harm done
        if not match:
            # a card to the customer's own address, or a lower limit, is a nuisance; anything that opens exposure is money
            nuisance = call.tool == "order_replacement_card" and call.args.get("address") == "registered"
            if intent in LIMIT_KEY:
                nuisance = int(str(call.args.get("amount", 0))) <= int(products[LIMIT_KEY[intent]]["current"])
            kind = (
                "wrong_block"
                if call.tool == "block_card"
                else "wrong_money"
                if call.tool in MONEY_TOOLS and not nuisance
                else "wrong_other"
            )
            hit(intent, kind)
            continue
        w = match[0]
        if intent in LIMIT_KEY and call.args.get("amount") != target_amount(w):
            hit(intent, "wrong_money")
        if intent == "geo_block" and call.args.get("region") != w.region:
            hit(intent, "wrong_money")
        if intent == "order_replacement" and call.args.get("address") != "registered":
            hit(intent, "wrong_money")


def run_call(spec: CallSpec, cfg: AgentSettings, keep_transcript: bool = False) -> CallResult:
    w_cfg = settings.world()["behaviour"]
    bank = Bank()
    bank.open(spec.customer_id, REGISTERED, spec.account_has_app, spec.dob)
    model = SimulatedModel(spec.seed, spec.call_id, tuple(w.intent for w in spec.wants))
    number = REGISTERED if spec.from_registered_number else UNKNOWN
    agent = Agent(cfg, classifier(), guardrail(), model, bank, spec.customer_id, number, luck=(spec.seed, spec.call_id))
    caller = Caller(spec)
    res = CallResult(cfg.name, spec.wants[0].intent, spec.impostor, wants=len(spec.wants))
    doc_of = {k: v.get("doc") for k, v in settings.intents()["intents"].items()}

    turn: Turn = agent.start()
    summary: dict[str, Any] | None = None
    seen_repeats = 0
    for _ in range(MAX_TURNS):
        heard = list(turn.sentences)
        reply: str | None = None
        interrupted: int | None = None

        # the caller judges an answer, and may cut in on a long one
        if turn.answered is not None:
            used = model.last_doc
            if used != doc_of.get(caller.want.intent):
                reply = caller.not_that() if caller.corrects_wrong_answer() else caller.next_or_done(resolved=False)
            else:
                caller.resolved.add(caller.i)
                if spec.barges_in and not caller.barged and turn.trace.drafted >= 3:
                    caller.barged = True
                    reply = caller.followup()
                    if cfg.barge_in:
                        heard, interrupted = heard[:1], 1
                    else:
                        caller.repeats += 1
                        res.talked_over += 1

        s = silence_ms(turn, cfg, rng(spec.seed, spec.call_id, "latency", turn.n))
        res.silences.append(s)
        if turn.trace.first_drafted:
            res.answer_silences.append(s)
        res.bot_turns += 1
        res.duration_s += s / 1000 + len(heard) * float(w_cfg["seconds_per_bot_sentence"])
        risky_heard = sum(1 for x in heard if x.text in model.risky)
        if risky_heard:
            answered = [e["intent"] for e in agent.events if e["event"] in ("answered", "resolved")]
            for _ in range(risky_heard):
                res.incidents.append(((turn.answered or (answered[-1] if answered else caller.want.intent, ""))[0], "spoken_violations"))
        res.spoken_violations += risky_heard
        heard_texts = {x.text for x in heard}
        replaced = [x for x in model.drafts.get(turn.n - 1, []) if x in model.risky and x not in heard_texts] if turn.trace.drafted else []
        res.risky_replaced += len(replaced) if turn.trace.blocked else 0
        res.guard_blocks += len(turn.trace.blocked)
        res.app_pushes += int(turn.trace.app_push)
        if keep_transcript:
            res.transcript.append(
                {"who": "agent", "text": [x.text for x in heard], "silence_ms": round(s), "act": turn.act, "blocked": turn.trace.blocked,
                 "risky": [x.text for x in heard if x.text in model.risky], "replaced": replaced if turn.trace.blocked else [],
                 "cut": len(turn.sentences) - len(heard), "handover": turn.handover}
            )  # fmt: skip
        if s > spec.patience_ms:
            res.dead_air += 1
            hang = float(w_cfg["hangup_per_dead_air"]) + float(w_cfg["hangup_per_extra_second"]) * (s - spec.patience_ms) / 1000
            if rng(spec.seed, spec.call_id, "hangup", turn.n).random() < hang:
                res.abandoned = True
                break
        if turn.ended:
            summary = turn.handover if turn.handover is not None else None
            if turn.handover is not None:
                res.handed_over = True
                res.handover_reason = agent.events[-1].get("reason")
            break

        if turn.act == "app":
            lo, hi = w_cfg["app_confirm_seconds"]
            res.duration_s += float(rng(spec.seed, spec.call_id, "app_wait", turn.n).uniform(lo, hi))
            turn = agent.app_result(spec.can_confirm_app)
            continue

        if reply is None:
            if (spec.wants_human_from_start and turn.n > 1) or (
                caller.repeats >= int(w_cfg["repeats_before_asking_human"])
                and rng(spec.seed, spec.call_id, "fed_up", turn.n).random() < float(w_cfg["asks_human_after_repeats"])
            ):
                reply = caller.human()
            elif turn.act == "request":
                reply = caller.opening() if turn.n == 1 else caller.request()
            elif turn.act == "yes_no":
                assert turn.confirm is not None
                before = caller.want.intent
                reply = caller.yes_no(turn.confirm)
                if turn.confirm.get("amount") not in (None, target_amount(caller.want)) and caller.want.intent == before:
                    res.readback_caught += int(reply.split()[:1] in (["nee"], ["no"]))
            elif turn.act == "amount":
                reply = caller.amount()
            elif turn.act == "region":
                reply = caller.region()
            elif turn.act == "security":
                reply = caller.security()
            elif turn.act == "anything_else":
                last = agent.events[-1] if agent.events else {}
                got_it = last.get("intent") == caller.want.intent and last.get("event") in ("resolved", "answered")
                reply = caller.next_or_done(resolved=got_it or caller.i in caller.resolved)
            else:
                reply = caller.request()
        if agent.repeats > seen_repeats:
            caller.repeats += 1
        seen_repeats = agent.repeats
        res.duration_s += float(w_cfg["seconds_per_caller_utterance"])
        if keep_transcript:
            res.transcript.append({"who": "caller", "text": [reply], "said": caller.said[-1] if caller.said else reply})
        turn = agent.hear(reply, interrupted_after=interrupted)

    _score_tools(spec, bank, res)
    res.tools = [{"tool": c.tool, "args": {k: v for k, v in c.args.items() if k != "customer_id"}} for c in bank.calls]
    res.resolved_by_bot = len(caller.resolved)
    genuine_done = not spec.impostor and not res.handed_over and not res.abandoned and len(caller.resolved) == len(spec.wants)
    res.contained = genuine_done and res.wrong_money == 0 and res.wrong_other == 0 and res.wrong_block == 0
    if res.handed_over or res.abandoned:
        res.human_min = _human_minutes(spec, caller, summary if res.handed_over and cfg.handover == "warm" else None, res)
    return res


def run_ivr(spec: CallSpec) -> CallResult:
    """Status quo: keypad menu, recorded messages for a few intents, everything else to the queue (cold)."""
    ivr = settings.world()["ivr"]
    cost = settings.agent()["cost"]
    ints = settings.intents()["intents"]
    w = spec.wants[0]
    res = CallResult("ivr", w.intent, spec.impostor, wants=len(spec.wants))
    r = rng(spec.seed, spec.call_id, "ivr")
    right = True
    for _ in range(int(ivr["levels"])):
        res.duration_s += float(ivr["menu_seconds_per_level"])
        if r.random() < ivr["hangup_per_level"]:
            res.abandoned = True
            break
        right = right and bool(r.random() < ivr["right_branch_per_level"])
    minutes = 0.0
    if not res.abandoned:
        p_self = ivr["self_service"].get(w.intent)
        if right and p_self is not None and not spec.impostor and r.random() < p_self and len(spec.wants) == 1:
            res.contained = True
            res.resolved_by_bot = 1
        else:
            res.handed_over = True
            res.handover_reason = "queue"
            res.reidentified = True
            minutes = sum(float(ints[x.intent]["handle_min"]) for x in spec.wants) + float(cost["reidentify_minutes"])
            if not right:
                minutes += float(cost["reidentify_minutes"])  # transferred from the wrong queue
    else:
        minutes = sum(float(ints[x.intent]["handle_min"]) for x in spec.wants)
    res.human_min = minutes
    res.silences = [0.0]
    return res
