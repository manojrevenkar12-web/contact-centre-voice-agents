"""Adapter for Azure Communication Services Call Automation events (CloudEvents JSON).

ACS sends `Microsoft.Communication.CallConnected` when a call is answered and `RecognizeCompleted` with the caller's
recognised speech. We map them to agent turns and answer with the text to play. In production a small worker calls the
ACS `play` / `startRecognizing` APIs with these actions; here the endpoint returns them so the mapping is testable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from voiceagents.platform.dialogue import Turn

CONNECTED = "Microsoft.Communication.CallConnected"
RECOGNIZED = "Microsoft.Communication.RecognizeCompleted"
DISCONNECTED = "Microsoft.Communication.CallDisconnected"


@dataclass(frozen=True)
class AcsInput:
    kind: str
    call_connection_id: str
    caller_number: str | None = None
    speech: str | None = None


def parse_event(event: dict[str, Any]) -> AcsInput | None:
    kind = str(event.get("type", ""))
    data = event.get("data") or {}
    cid = str(data.get("callConnectionId", ""))
    if not cid:
        return None
    if kind == CONNECTED:
        return AcsInput(kind, cid, caller_number=(data.get("caller") or {}).get("phoneNumber", {}).get("value"))
    if kind == RECOGNIZED:
        speech = ((data.get("speechResult") or {}).get("speech")) or ""
        return AcsInput(kind, cid, speech=str(speech))
    if kind == DISCONNECTED:
        return AcsInput(kind, cid)
    return None


def actions(turn: Turn, lang: str) -> list[dict[str, Any]]:
    voice = "nl-NL-FennaNeural" if lang == "nl" else "en-GB-SoniaNeural"
    out: list[dict[str, Any]] = [{"type": "play", "text": s.text, "voice": voice} for s in turn.sentences]
    if turn.handover is not None:
        out.append({"type": "transfer", "target": "contact-centre-queue", "context": turn.handover})
    elif turn.act == "end":
        out.append({"type": "hangUp"})
    elif turn.act != "app":
        out.append({"type": "startRecognizing", "interruptPrompt": True, "language": "nl-NL" if lang == "nl" else "en-GB"})
    return out
