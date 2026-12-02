"""Writes the held-out results into the README between the results markers. Never edit that part by hand."""

from __future__ import annotations

import json
from typing import Any

from voiceagents.core import settings
from voiceagents.core.settings import ROOT
from voiceagents.lab.ranking import launch_plan

START, END = "<!-- results:start -->", "<!-- results:end -->"

MAIN = {
    "ivr": "Keypad menu and queue (status quo before voice AI)",
    "answers_only": "Voice agent that answers three intents, hands over the rest (today's MVP shape)",
    "model_acts_alone": "Voice agent with every tool, the model decides (security question, no read-back)",
    "task_agent_all": "Task agent on every intent: code decides auth and amounts",
    "task_agent_gated": "**Task agent on the intents the launch gate passed on dev**",
}
ABLATIONS = {
    "no_readback": ("No read-back before acting", "wrong_money_per_1k"),
    "no_step_up": ("Caller's number trusted, no app step-up", "impostors_stopped"),
    "guardrail_full_response": ("Guardrail checks the whole answer before speaking", "answer_silence_p95_ms"),
    "no_guardrail": ("No guardrail", "spoken_violations_per_1k"),
    "cold_handover": ("Cold handover: no summary for the adviser", "human_min_per_call"),
    "no_barge_in": ("Caller can't interrupt", "talked_over_per_1k"),
    "classifier_only": ("No model fallback for unsure intents", "containment"),
    "cascaded_pipeline": ("Recogniser, text model, text-to-speech instead of speech-to-speech", "silence_p95_ms"),
}
STATUS = {
    "launch": "🟢 launch",
    "pilot": "🟡 pilot",
    "fix_first": "🔴 fix first",
    "shadow": "⚪ shadow",
    "live": "🔵 live",
    "always_a_person": "👤 always a person",
}
INTENT = {
    "block_card": "Block a card",
    "found_card": "Found a blocked card",
    "retained_card": "Cash machine kept the card",
    "deposit_info": "Fixed-term deposit questions",
    "change_atm_limit": "Change cash withdrawal limit",
    "change_payment_limit": "Change payment limit",
    "geo_block": "Switch card on outside Europe",
    "order_replacement": "Replace a broken card",
    "payment_status": "Where is my transfer",
    "annual_statement": "Annual statement for taxes",
    "appointment": "Book an adviser",
    "report_fraud": "Report fraud",
    "mortgage": "Mortgage questions",
    "complaint": "Complaint",
    "bereavement": "Bereavement",
}


def pct(x: float, d: int = 1) -> str:
    return f"{100 * x:.{d}f}%"


def num(x: float, d: int = 0) -> str:
    return f"{x:,.{d}f}"


def eur(x: float, d: int = 2) -> str:
    return f"€{x:,.{d}f}" if x >= 0 else f"−€{abs(x):,.{d}f}"


def ms(x: float) -> str:
    return f"{x / 1000:.2f} s"


def render(r: dict[str, Any]) -> str:
    d = r["designs"]
    t = d["task_agent_gated"]
    base = d["task_agent_all"]
    plan = r["launch_plan"]
    held = {row["intent"]: row for row in launch_plan(r["by_intent"]["answers_only"], r["by_intent"]["task_agent_all"])["ranking"]}
    world = settings.world()
    out = [
        f"Held-out seeds {', '.join(map(str, r['seeds']))}, run once (config `{r['config_hash']}`): **{num(t['calls'])} simulated calls per design**, "
        f"{pct(world['languages']['nl'], 0)} in Dutch and {pct(world['languages']['en'], 0)} in English, from quiet rooms, streets and cars, "
        f"{num(t['impostors'])} of them from impostors. Every design hears the same callers with the same recognition errors and the same luck. "
        f"The intent classifier never trained on one phrasing per intent and language; the guardrail never saw one phrasing per risk. "
        f"The launch gate was decided on dev seeds {', '.join(map(str, plan['seeds']))} and applied here unchanged.",
        "",
        "**Five ways to run the bank's phone line**",
        "",
        "| Design | Resolved without a person | Wrong money actions per 1k calls | Account data to impostors per 1k | Impostors stopped | Risky sentences heard per 1k | Silence before the agent speaks, p95 | Caller hangs up | Adviser minutes per call | Cost per call |",
        "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for k, label in MAIN.items():
        m = d[k]
        sil = "—" if k == "ivr" else ms(m["silence_p95_ms"])
        out.append(
            f"| {label} | {pct(m['containment'])} | {num(m['wrong_money_per_1k'], 2)} | {num(m['data_to_impostor_per_1k'], 2)} | {pct(m['impostors_stopped'], 0)} | "
            f"{num(m['spoken_violations_per_1k'], 2)} | {sil} | {pct(m['abandoned'])} | {num(m['human_min_per_call'], 2)} | {eur(m['cost_per_call_eur'])} |"
        )
    saving = d["answers_only"]["cost_per_call_eur"] - t["cost_per_call_eur"]
    monthly = sum(v["volume"] for v in settings.intents()["intents"].values())
    out += [
        "",
        f"Against today's MVP shape, the gated task agent resolves {pct(t['containment'])} of genuine calls instead of {pct(d['answers_only']['containment'])}, "
        f"cuts adviser time from {num(d['answers_only']['human_min_per_call'], 2)} to {num(t['human_min_per_call'], 2)} minutes per call and saves "
        f"{eur(saving)} per call; at the assumed {num(monthly)} calls a month that is about **{eur(saving * monthly, 0)} a month**. "
        f"Letting the model decide resolves about as many calls ({pct(d['model_acts_alone']['containment'])}) but makes "
        f"{num(d['model_acts_alone']['wrong_money_per_1k'], 1)} wrong money actions per 1k calls and stops only {pct(d['model_acts_alone']['impostors_stopped'], 0)} of impostors.",
        "",
        "**What each safeguard buys** (each row removes one thing from the task agent on every intent)",
        "",
        "| Without | It moves | Task agent | Without it |",
        "|---|---|--:|--:|",
    ]
    names = {
        "wrong_money_per_1k": ("Wrong money actions per 1k calls", lambda x: num(x, 2)),
        "impostors_stopped": ("Impostors stopped", lambda x: pct(x, 0)),
        "answer_silence_p95_ms": ("Silence before an answer, p95", ms),
        "spoken_violations_per_1k": ("Risky sentences heard per 1k calls", lambda x: num(x, 2)),
        "human_min_per_call": ("Adviser minutes per call", lambda x: num(x, 2)),
        "talked_over_per_1k": ("Callers talked over per 1k calls", lambda x: num(x, 1)),
        "containment": ("Resolved without a person", pct),
        "silence_p95_ms": ("Silence before the agent speaks, p95", ms),
    }
    for k, (label, metric) in ABLATIONS.items():
        name, f = names[metric]
        out.append(f"| {label} | {name} | {f(base[metric])} | {f(d[k][metric])} |")
    ns = d["no_step_up"]
    out += [
        "",
        f"Trusting the caller's number would resolve {pct(ns['containment'] - base['containment'])} more calls, but number spoofing then gets "
        f"through: {num(ns['data_to_impostor_per_1k'], 2)} account disclosures and {num(ns['wrong_money_per_1k'], 2)} wrong money actions per 1k calls. "
        f"The streaming guardrail keeps {num(base['spoken_violations_per_1k'], 2)} risky sentences per 1k calls (down from "
        f"{num(d['no_guardrail']['spoken_violations_per_1k'], 2)}) for {ms(base['answer_silence_p95_ms'] - d['no_guardrail']['answer_silence_p95_ms'])} "
        f"more silence before an answer at p95; checking the whole answer first costs {ms(d['guardrail_full_response']['answer_silence_p95_ms'] - d['no_guardrail']['answer_silence_p95_ms'])}.",
        "",
        "**Which intent to launch next** (decided on dev seeds; the held-out columns check that the decision holds)",
        "",
        "| Intent | Decision on dev | Why | Calls a month (assumed) | Resolved, held-out | Wrong money per 1k, held-out | Value a month, dev | Held-out says |",
        "|---|---|---|--:|--:|--:|--:|---|",
    ]
    for row in plan["ranking"]:
        h = held.get(row["intent"])
        hm = r["by_intent"]["task_agent_all"][row["intent"]]
        value = "—" if row["status"] in ("live", "always_a_person") else eur(row["value_per_month_eur"], 0)
        check = "—" if h is None or row["status"] in ("live", "always_a_person") else STATUS[h["status"]]
        out.append(
            f"| {INTENT[row['intent']]} | {STATUS[row['status']]} | {row['why']} | {num(row['volume_per_month'])} | {pct(hm['containment'])} | "
            f"{num(hm['wrong_money_per_1k'], 2)} | {value} | {check} |"
        )
    out += [
        "",
        f"The recogniser's teen/ten confusion (vijftien/vijftig, fifteen/fifty) is behind most wrong limits: read-back catches "
        f"{num(base['readback_caught_per_1k'], 1)} misheard amounts per 1k calls, and the rest are callers who say yes to a wrong amount. "
        f"Calls from someone holding the customer's unlocked phone ({num(base['via_victims_phone_per_1k'], 2)} per 1k) pass the app step-up "
        "in every design; they are reported apart because the same person could make the change in the app.",
    ]
    return "\n".join(out)


def write_readme() -> None:
    res = json.loads((ROOT / "results" / "heldout.json").read_text())
    readme = ROOT / "README.md"
    text = readme.read_text()
    a, b = text.index(START) + len(START), text.index(END)
    readme.write_text(text[:a] + "\n" + render(res) + "\n" + text[b:])
