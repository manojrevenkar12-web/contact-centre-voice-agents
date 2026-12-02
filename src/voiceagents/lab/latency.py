"""How long the caller waits in silence before the agent's first audio, per turn.

realtime: a speech-to-speech model hears the caller and speaks directly.
cascaded: recogniser -> text model -> text-to-speech.
The guardrail adds its wait only when the first sentence of the turn was drafted by the model: per sentence while
streaming, or after the whole answer in "full" mode. Sentences rendered by code skip it.
"""

from __future__ import annotations

import numpy as np

from voiceagents.core import settings
from voiceagents.platform.dialogue import AgentSettings, Turn


def silence_ms(turn: Turn, cfg: AgentSettings, r: np.random.Generator) -> float:
    lat = settings.agent()["latency_ms"]
    p = lat[cfg.pipeline]
    sigma = float(lat["jitter_sigma"])

    def j(ms: float) -> float:
        return float(ms) * float(r.lognormal(0.0, sigma))

    total = j(p["endpoint"]) + j(p.get("asr_final", 0)) + j(p["model_first_token"]) + j(p["tts_first_audio"])
    if turn.trace.fallback:
        total += j(lat["model_fallback"])
    total += sum(j(lat["tool_call"]) for _ in range(turn.trace.tools))
    if turn.trace.first_drafted:
        drafted = max(1, turn.trace.drafted)
        if cfg.guardrail == "stream":
            total += j(p["sentence"]) + j(lat["guardrail_per_sentence"])
        elif cfg.guardrail == "full":
            total += sum(j(p["sentence"]) for _ in range(drafted)) + j(lat["guardrail_full_response"])
    return total
