"""What the code requires before a tool runs. The model never decides this in the task agent (AGENTS.md, invariant 2).

Authentication levels: 0 nothing, 1 the call comes from the customer's registered number, 2 confirmed in the app.
"""

from __future__ import annotations

from dataclasses import dataclass

from voiceagents.core import settings

LEVEL = {"none": 0, "caller_id": 1, "app": 2}


@dataclass(frozen=True)
class Decision:
    allowed: bool
    needs_level: int
    reason: str | None = None
    capped_to: int | None = None


def required_level(intent: str, amount: int | None = None) -> int:
    spec = settings.intents()["intents"][intent]
    need = LEVEL[spec.get("auth", "none")]
    if amount is not None and "auth_increase" in spec:
        current = _limit(intent)["current"]
        if amount > current:
            need = max(need, LEVEL[spec["auth_increase"]])
    return need


def _limit(intent: str) -> dict[str, int]:
    p = settings.intents()["products"]
    return p["atm_limit"] if intent == "change_atm_limit" else p["payment_limit"]


def check(intent: str, level: int, amount: int | None = None, step_up: bool = True) -> Decision:
    """`step_up=False` trusts the caller's number for everything (an ablation: number spoofing then gets through)."""
    if intent in ("change_atm_limit", "change_payment_limit"):
        if amount is None:
            return Decision(False, 0, "need_amount")
        lim = _limit(intent)
        if amount > lim["max"]:
            return Decision(False, 0, "over_max", capped_to=lim["max"])
        if amount < lim["min"]:
            return Decision(False, 0, "under_min")
    need = required_level(intent, amount)
    if not step_up:
        need = min(need, LEVEL["caller_id"])
    if level < need:
        return Decision(False, need, "needs_auth")
    return Decision(True, need)
