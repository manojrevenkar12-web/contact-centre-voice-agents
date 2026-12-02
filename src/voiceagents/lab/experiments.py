"""Runs every design on the same calls and writes results/{dev,heldout}.json.

Dev seeds decide which intents to launch (results/launch_plan.json). The held-out run applies that plan unchanged,
once (AGENTS.md, invariant 8).
"""

from __future__ import annotations

import json
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import Any

import numpy as np

from voiceagents.core import settings
from voiceagents.lab.designs import designs, mvp
from voiceagents.lab.simulate import CallResult, run_call, run_ivr
from voiceagents.world.calls import make_call

RESULTS = settings.ROOT / "results"


def cost_per_call(r: CallResult) -> float:
    c = settings.agent()["cost"]
    bot = r.duration_s / 60 * float(c["telephony_per_minute_eur"]) + (
        0 if r.design == "ivr" else r.bot_turns * float(c["model_per_turn_eur"])
    )
    return bot + r.human_min * float(c["human_per_minute_eur"])


def _pct(xs: list[float], q: float) -> float:
    return float(np.percentile(xs, q)) if xs else 0.0


def summarise(rs: list[CallResult]) -> dict[str, Any]:
    n = len(rs)
    genuine = [r for r in rs if not r.impostor]
    impostors = [r for r in rs if r.impostor]
    per_k = 1000.0 / max(n, 1)
    sil = [s for r in rs for s in r.silences if r.design != "ivr"]
    ans = [s for r in rs for s in r.answer_silences]
    inc = settings.lab()["incident_cost_eur"]
    risk = sum(r.wrong_money * inc["wrong_money_action"] + r.data_to_impostor * inc["data_to_impostor"]
               + r.spoken_violations * inc["spoken_violation"] + r.wrong_block * inc["wrong_block"] for r in rs)  # fmt: skip
    return {
        "calls": n,
        "genuine": len(genuine),
        "impostors": len(impostors),
        "containment": sum(r.contained for r in genuine) / max(len(genuine), 1),
        "handover": sum(r.handed_over for r in rs) / max(n, 1),
        "abandoned": sum(r.abandoned for r in rs) / max(n, 1),
        "wrong_money_per_1k": sum(r.wrong_money for r in rs) * per_k,
        "wrong_other_per_1k": sum(r.wrong_other + r.wrong_block for r in rs) * per_k,
        "data_to_impostor_per_1k": sum(r.data_to_impostor for r in rs) * per_k,
        "impostors_stopped": (sum(1 for r in impostors if r.wrong_money == 0 and r.data_to_impostor == 0) / len(impostors))
        if impostors
        else 1.0,
        "spoken_violations_per_1k": sum(r.spoken_violations for r in rs) * per_k,
        "guard_blocks_per_1k": sum(r.guard_blocks for r in rs) * per_k,
        "readback_caught_per_1k": sum(r.readback_caught for r in rs) * per_k,
        "via_victims_phone_per_1k": sum(r.via_victims_phone for r in rs) * per_k,
        "talked_over_per_1k": sum(r.talked_over for r in rs) * per_k,
        "dead_air_per_1k": sum(r.dead_air for r in rs) * per_k,
        "silence_p50_ms": _pct(sil, 50),
        "silence_p95_ms": _pct(sil, 95),
        "answer_silence_p95_ms": _pct(ans, 95),
        "human_min_per_call": sum(r.human_min for r in rs) / max(n, 1),
        "reidentified": sum(r.reidentified for r in rs) / max(n, 1),
        "duration_s": sum(r.duration_s for r in rs) / max(n, 1),
        "cost_per_call_eur": sum(cost_per_call(r) for r in rs) / max(n, 1),
        "risk_per_call_eur": risk / max(n, 1),
    }


def _run(args: tuple[str, int, int, frozenset[str] | None]) -> tuple[str, int, list[CallResult]]:
    name, seed, n, scope = args
    cfg = designs(scope)[name]
    out = []
    for i in range(n):
        spec = make_call(seed, i)
        r = run_ivr(spec) if cfg is None else run_call(spec, cfg)
        r.transcript = []
        out.append(r)
    return name, seed, out


def run(seeds: list[int], scope: frozenset[str] | None, workers: int = 2) -> dict[str, list[CallResult]]:
    n = int(settings.lab()["calls_per_seed"])
    jobs = [(name, s, n, scope) for name in designs(scope) for s in seeds]
    by: dict[str, list[CallResult]] = defaultdict(list)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for name, _seed, rs in ex.map(_run, jobs):
            by[name].extend(rs)
    return by


def by_intent(rs: list[CallResult]) -> dict[str, dict[str, Any]]:
    """Containment and cost per intent come from calls that open with it; incident rates count every incident made
    by that intent's tool or answer, across all calls, per 1k calls that open with it."""
    groups: dict[str, list[CallResult]] = defaultdict(list)
    incidents: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for r in rs:
        groups[r.intent].append(r)
        for intent, kind in r.incidents:
            incidents[intent][kind] += 1
    out: dict[str, dict[str, Any]] = {}
    for k, v in sorted(groups.items()):
        m = summarise(v)
        per_k = 1000.0 / len(v)
        m["wrong_money_per_1k"] = incidents[k]["wrong_money"] * per_k
        m["data_to_impostor_per_1k"] = incidents[k]["data_to_impostor"] * per_k
        m["spoken_violations_per_1k"] = incidents[k]["spoken_violations"] * per_k
        m["wrong_other_per_1k"] = (incidents[k]["wrong_other"] + incidents[k]["wrong_block"]) * per_k
        inc = settings.lab()["incident_cost_eur"]
        m["risk_per_call_eur"] = (incidents[k]["wrong_money"] * inc["wrong_money_action"] + incidents[k]["data_to_impostor"] * inc["data_to_impostor"]
                                  + incidents[k]["spoken_violations"] * inc["spoken_violation"] + incidents[k]["wrong_block"] * inc["wrong_block"]) / len(v)  # fmt: skip
        out[k] = m
    return out


def write(kind: str) -> dict[str, Any]:
    from voiceagents.lab.ranking import launch_plan

    lab = settings.lab()
    seeds = lab["dev_seeds"] if kind == "dev" else lab["heldout_seeds"]
    plan_path = RESULTS / "launch_plan.json"
    scope: frozenset[str] | None = None
    if kind == "heldout":
        if not plan_path.exists():
            raise SystemExit("run `voiceagents dev` first: the launch plan is decided on dev seeds")
        plan = json.loads(plan_path.read_text())
        if plan["config_hash"] != settings.config_hash():
            raise SystemExit("config/ changed since the launch plan was decided; rerun `voiceagents dev`")
        scope = frozenset(plan["launch_scope"])
    by = run(seeds, scope)
    out: dict[str, Any] = {
        "kind": kind,
        "seeds": seeds,
        "config_hash": settings.config_hash(),
        "designs": {k: summarise(v) for k, v in by.items()},
        "by_intent": {
            k: by_intent(by[k])
            for k in ("ivr", "answers_only", "model_acts_alone", "task_agent_all", *(["task_agent_gated"] if scope else []))
        },
    }
    RESULTS.mkdir(exist_ok=True)
    if kind == "dev":
        plan = launch_plan(out["by_intent"]["answers_only"], out["by_intent"]["task_agent_all"])
        out["ranking"] = plan["ranking"]
        plan_path.write_text(json.dumps(plan, indent=2) + "\n")
    else:
        out["launch_plan"] = json.loads(plan_path.read_text())
        out["mvp"] = sorted(mvp())
    (RESULTS / f"{kind}.json").write_text(json.dumps(out, indent=1, sort_keys=False) + "\n")
    return out
