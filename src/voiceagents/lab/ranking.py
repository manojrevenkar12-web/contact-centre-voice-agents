"""Which intent to launch next: replay each intent's calls through the task agent, check the launch gate, and rank
by monthly value against today's voice MVP (which hands those calls to a person).

Value per month = volume x (cost per call today - cost per call with the agent - incident cost per call with the agent).
Volumes and incident costs are assumptions in config/; the gate is in config/lab.yaml.
"""

from __future__ import annotations

from typing import Any

from voiceagents.core import settings


def gate(m: dict[str, Any]) -> tuple[str, str]:
    g = settings.lab()["launch_gate"]
    if m["calls"] < g["min_calls"]:
        return "shadow", f"only {m['calls']} replayed calls; run in shadow mode first"
    if m["wrong_money_per_1k"] > g["max_wrong_money_actions_per_1k"]:
        return "fix_first", f"{m['wrong_money_per_1k']:.1f} wrong money actions per 1k calls"
    if m["data_to_impostor_per_1k"] > g["max_data_to_impostors_per_1k"]:
        return "fix_first", f"{m['data_to_impostor_per_1k']:.1f} disclosures to impostors per 1k calls"
    if m["spoken_violations_per_1k"] > g["max_spoken_violations_per_1k"]:
        return "fix_first", f"{m['spoken_violations_per_1k']:.1f} risky sentences heard per 1k calls"
    if m["containment"] < g["min_containment"]:
        return "pilot", f"safe, but only {100 * m['containment']:.0f}% of calls resolved"
    return "launch", "passes every gate"


def launch_plan(today: dict[str, dict[str, Any]], agent: dict[str, dict[str, Any]]) -> dict[str, Any]:
    ints = settings.intents()["intents"]
    live = set(settings.intents()["mvp_live"])
    rows = []
    for intent, spec in ints.items():
        if intent not in agent:
            continue
        m, base = agent[intent], today[intent]
        if spec["kind"] == "handover":
            status, why = "always_a_person", "a person handles it; the agent passes a summary"
        elif intent in live:
            status, why = "live", "in today's voice MVP"
        else:
            status, why = gate(m)
        saving = base["cost_per_call_eur"] - m["cost_per_call_eur"] - m["risk_per_call_eur"]
        rows.append(
            {
                "intent": intent,
                "kind": spec["kind"],
                "status": status,
                "why": why,
                "volume_per_month": spec["volume"],
                "calls": m["calls"],
                "containment": m["containment"],
                "wrong_money_per_1k": m["wrong_money_per_1k"],
                "data_to_impostor_per_1k": m["data_to_impostor_per_1k"],
                "spoken_violations_per_1k": m["spoken_violations_per_1k"],
                "cost_today_eur": base["cost_per_call_eur"],
                "cost_agent_eur": m["cost_per_call_eur"],
                "risk_agent_eur": m["risk_per_call_eur"],
                "value_per_month_eur": spec["volume"] * saving,
            }
        )
    order = {"launch": 0, "pilot": 1, "fix_first": 2, "shadow": 3, "live": 4, "always_a_person": 5}
    rows.sort(key=lambda r: (order[r["status"]], -r["value_per_month_eur"]))
    scope = sorted(live | {r["intent"] for r in rows if r["status"] == "launch"})
    return {
        "decided_on": "dev",
        "seeds": settings.lab()["dev_seeds"],
        "config_hash": settings.config_hash(),
        "launch_scope": scope,
        "ranking": rows,
    }
