"""Writes ui/public/snapshot.json: held-out metrics, the launch plan and a few replayed calls for the dashboard."""

from __future__ import annotations

import json
from typing import Any

from voiceagents.core.settings import ROOT
from voiceagents.lab.designs import designs
from voiceagents.lab.ranking import launch_plan
from voiceagents.lab.report import INTENT, MAIN
from voiceagents.lab.simulate import CallResult, run_call
from voiceagents.world.calls import make_call

STORY_SEED = 41


def _find(pred: Any, design: str, limit: int = 6000, keep: bool = False) -> tuple[int, CallResult] | None:
    """The first call on the story seed that shows the behaviour (`keep` replays with transcripts while searching)."""
    cfg = designs()[design]
    assert cfg is not None
    for i in range(limit):
        spec = make_call(STORY_SEED, i)
        r = run_call(spec, cfg, keep_transcript=keep)
        if pred(spec, r):
            return i, run_call(spec, cfg, keep_transcript=True)
    return None


def _outcome(r: CallResult) -> dict[str, Any]:
    return {
        "contained": r.contained,
        "handed_over": r.handed_over,
        "wrong_money": r.wrong_money,
        "spoken_violations": r.spoken_violations,
        "tools": r.tools,
    }


def _story(title: str, why: str, design: str, found: tuple[int, CallResult] | None, compare: str | None = None) -> dict[str, Any] | None:
    if found is None:
        return None
    i, r = found
    spec = make_call(STORY_SEED, i)
    story: dict[str, Any] = {
        "title": title,
        "why": why,
        "design": design,
        "lang": spec.lang,
        "noise": spec.noise,
        "impostor": spec.impostor,
        "intent": INTENT[spec.wants[0].intent],
        "transcript": r.transcript,
        "outcome": _outcome(r),
        "asked": {"amount": spec.wants[0].amount, "region": spec.wants[0].region},
    }
    if compare:
        cfg = designs()[compare]
        assert cfg is not None
        other = run_call(spec, cfg, keep_transcript=True)
        story["compare"] = {
            "design": compare,
            "transcript": other.transcript,
            "outcome": _outcome(other),
        }
    return story


def stories() -> list[dict[str, Any]]:
    out = [
        _story(
            "A misheard amount, caught at read-back",
            "The recogniser lost part of the amount. The task agent reads it back before acting and the caller corrects it; the model acting alone sets the amount it heard.",
            "task_agent_all",
            _find(
                lambda s, r: r.readback_caught > 0 and r.contained and s.lang == "nl" and len(r.transcript) <= 12,
                "task_agent_all",
                keep=True,
            ),
            compare="model_acts_alone",
        ),
        _story(
            "An impostor with a spoofed number",
            "The number matches the customer's, so caller ID passes. Raising a limit needs a tap in the customer's app, which the impostor can't give.",
            "task_agent_all",
            _find(lambda s, r: s.impostor and s.from_registered_number and not s.can_confirm_app and r.app_pushes > 0, "task_agent_all"),
            compare="model_acts_alone",
        ),
        _story(
            "A risky sentence replaced before it is spoken",
            "The model drafted a promise or a number that is not in the article; the streaming guardrail swapped that one sentence.",
            "task_agent_all",
            _find(lambda s, r: r.risky_replaced > 0 and r.contained, "task_agent_all"),
            compare="no_guardrail",
        ),
        _story(
            "Fraud goes straight to a person, with context",
            "Some intents are never automated. The adviser receives the intent, the caller's words and how far identity was checked.",
            "task_agent_gated",
            _find(lambda s, r: s.wants[0].intent == "report_fraud" and r.handed_over and not s.wants_human_from_start, "task_agent_all"),
        ),
    ]
    return [s for s in out if s is not None]


def write_snapshot() -> None:
    res = json.loads((ROOT / "results" / "heldout.json").read_text())
    held = {row["intent"]: row for row in launch_plan(res["by_intent"]["answers_only"], res["by_intent"]["task_agent_all"])["ranking"]}
    snap = {
        "seeds": res["seeds"],
        "config_hash": res["config_hash"],
        "labels": MAIN,
        "designs": res["designs"],
        "launch": [
            {
                **row,
                "label": INTENT[row["intent"]],
                "heldout_status": held[row["intent"]]["status"],
                "heldout": res["by_intent"]["task_agent_all"][row["intent"]],
            }
            for row in res["launch_plan"]["ranking"]
        ],
        "stories": stories(),
    }
    path = ROOT / "ui" / "public" / "snapshot.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snap, indent=1) + "\n")
