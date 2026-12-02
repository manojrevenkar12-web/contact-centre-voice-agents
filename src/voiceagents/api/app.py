"""HTTP API for the voice agent.

POST /v1/calls                              start a call (caller number, claimed customer)
POST /v1/calls/{id}/utterances              what the caller said -> the agent's turn
POST /v1/calls/{id}/utterances:stream       same, as server-sent events: one event per sentence once it passes the guardrail
POST /v1/calls/{id}/app-confirmation        the customer confirmed (or not) in the banking app
GET  /v1/calls/{id}                         transcript, events, handover summary
POST /acs/events                            Azure Communication Services Call Automation events
GET  /v1/launch-plan                        which intents to launch next (decided on dev seeds)
GET  /healthz, /metrics
"""

from __future__ import annotations

import json
import threading
import uuid
from collections.abc import Iterator
from dataclasses import asdict
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

from voiceagents.api import acs
from voiceagents.core.settings import ROOT
from voiceagents.lab.designs import automatable
from voiceagents.lab.training import classifier, guardrail
from voiceagents.llm.clients import from_env
from voiceagents.llm.llm_model import LLMModel
from voiceagents.platform.bank import Bank
from voiceagents.platform.dialogue import Agent, AgentSettings, Turn
from voiceagents.platform.model import Model, SimulatedModel

TURNS = Counter("voice_turns_total", "Agent turns", ["act"])
HANDOVERS = Counter("voice_handovers_total", "Handovers to a person", ["reason"])
BLOCKED = Counter("voice_guardrail_blocks_total", "Drafted sentences the guardrail replaced", ["reason"])
TOOLS = Histogram("voice_tool_calls_per_turn", "Tool calls per turn", buckets=(0, 1, 2, 3))

DEMO_NUMBER = "+31612345678"


class StartCall(BaseModel):
    caller_number: str = DEMO_NUMBER
    customer_id: str = "demo"


class Utterance(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    interrupted_after: int | None = Field(default=None, ge=0)


class AppConfirmation(BaseModel):
    confirmed: bool


def _launch_scope() -> frozenset[str]:
    plan = ROOT / "results" / "launch_plan.json"
    if plan.exists():
        return frozenset(json.loads(plan.read_text())["launch_scope"])
    return automatable()


def turn_json(t: Turn) -> dict[str, Any]:
    return {
        "turn": t.n,
        "sentences": [{"text": s.text, "drafted": s.drafted} for s in t.sentences],
        "act": t.act,
        "confirm": t.confirm,
        "handover": t.handover,
        "guardrail_blocked": t.trace.blocked,
        "tool_calls": t.trace.tools,
    }


class Calls:
    def __init__(self, scope: frozenset[str]) -> None:
        self.cfg = AgentSettings("api", scope)
        self.agents: dict[str, Agent] = {}
        self.lock = threading.Lock()
        self.client = from_env()

    def model(self, call_id: str) -> Model:
        return LLMModel(self.client) if self.client else SimulatedModel(0, int(call_id[:7], 16))

    def start(self, req: StartCall) -> tuple[str, Turn]:
        call_id = uuid.uuid4().hex[:12]
        bank = Bank()
        bank.open(req.customer_id, DEMO_NUMBER, has_app=True, dob="12 mei 1984")
        agent = Agent(self.cfg, classifier(), guardrail(), self.model(call_id), bank, req.customer_id, req.caller_number, luck=(call_id,))
        with self.lock:
            self.agents[call_id] = agent
        return call_id, agent.start()

    def get(self, call_id: str) -> Agent:
        agent = self.agents.get(call_id)
        if agent is None:
            raise HTTPException(404, "unknown call")
        return agent


def _observe(t: Turn) -> None:
    TURNS.labels(t.act).inc()
    TOOLS.observe(t.trace.tools)
    for r in t.trace.blocked:
        BLOCKED.labels(r).inc()
    if t.handover is not None:
        HANDOVERS.labels(str(t.handover.get("reason", "cold"))).inc()


def create_app(scope: frozenset[str] | None = None) -> FastAPI:
    classifier()
    guardrail()
    calls = Calls(scope if scope is not None else _launch_scope())
    acs_calls: dict[str, str] = {}
    app = FastAPI(title="contact-centre-voice-agents", version="0.1.0")

    @app.exception_handler(HTTPException)
    async def _http_error(_: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse({"error": exc.detail}, status_code=exc.status_code)

    @app.get("/healthz")
    def healthz() -> dict[str, Any]:
        return {"ok": True, "scope": sorted(calls.cfg.scope), "model": "llm" if calls.client else "simulated"}

    @app.get("/metrics")
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.post("/v1/calls", status_code=201)
    def start(req: StartCall) -> dict[str, Any]:
        call_id, t = calls.start(req)
        _observe(t)
        return {"call_id": call_id, **turn_json(t)}

    def _hear(call_id: str, u: Utterance) -> Turn:
        agent = calls.get(call_id)
        if agent.ended:
            raise HTTPException(409, "call has ended")
        if agent.stage == "app":
            raise HTTPException(409, "waiting for the app confirmation")
        t = agent.hear(u.text, interrupted_after=u.interrupted_after)
        _observe(t)
        return t

    @app.post("/v1/calls/{call_id}/utterances")
    def utterance(call_id: str, u: Utterance) -> dict[str, Any]:
        return turn_json(_hear(call_id, u))

    @app.post("/v1/calls/{call_id}/utterances:stream")
    def utterance_stream(call_id: str, u: Utterance) -> StreamingResponse:
        t = _hear(call_id, u)

        def events() -> Iterator[str]:
            for i, s in enumerate(t.sentences):
                yield f"event: sentence\ndata: {json.dumps({'index': i, 'text': s.text, 'drafted': s.drafted})}\n\n"
            yield f"event: turn\ndata: {json.dumps(turn_json(t))}\n\n"

        return StreamingResponse(events(), media_type="text/event-stream")

    @app.post("/v1/calls/{call_id}/app-confirmation")
    def app_confirmation(call_id: str, body: AppConfirmation) -> dict[str, Any]:
        agent = calls.get(call_id)
        if agent.stage != "app":
            raise HTTPException(409, "no app confirmation pending")
        t = agent.app_result(body.confirmed)
        _observe(t)
        return turn_json(t)

    @app.get("/v1/calls/{call_id}")
    def get_call(call_id: str) -> dict[str, Any]:
        agent = calls.get(call_id)
        return {
            "call_id": call_id,
            "language": agent.lang,
            "verified_level": agent.level,
            "ended": agent.ended,
            "transcript": [{"who": w, "text": t} for w, t in agent.transcript],
            "events": agent.events,
            "tool_calls": [asdict(c) for c in agent.bank.calls],
        }

    @app.post("/acs/events")
    async def acs_events(request: Request) -> dict[str, Any]:
        body = await request.json()
        events = body if isinstance(body, list) else [body]
        out = []
        for ev in events:
            parsed = acs.parse_event(ev)
            if parsed is None:
                continue
            if parsed.kind == acs.CONNECTED:
                call_id, t = calls.start(StartCall(caller_number=parsed.caller_number or "unknown"))
                acs_calls[parsed.call_connection_id] = call_id
            elif parsed.kind == acs.RECOGNIZED and parsed.call_connection_id in acs_calls:
                t = _hear(acs_calls[parsed.call_connection_id], Utterance(text=parsed.speech or "..."))
            elif parsed.kind == acs.DISCONNECTED:
                acs_calls.pop(parsed.call_connection_id, None)
                continue
            else:
                continue
            _observe(t)
            agent = calls.get(acs_calls[parsed.call_connection_id])
            out.append({"callConnectionId": parsed.call_connection_id, "actions": acs.actions(t, agent.lang)})
        return {"results": out}

    @app.get("/v1/launch-plan")
    def launch_plan() -> dict[str, Any]:
        plan = ROOT / "results" / "launch_plan.json"
        if not plan.exists():
            raise HTTPException(404, "no launch plan yet: run `voiceagents dev`")
        data: dict[str, Any] = json.loads(plan.read_text())
        return data

    return app
