"""The designs compared on the same calls. Add a design here, label it in report.py, and assert in
tests/test_designs.py the metric it should move."""

from __future__ import annotations

from dataclasses import replace

from voiceagents.core import settings
from voiceagents.platform.dialogue import AgentSettings


def automatable() -> frozenset[str]:
    return frozenset(k for k, v in settings.intents()["intents"].items() if v["kind"] in ("info", "action"))


def mvp() -> frozenset[str]:
    return frozenset(settings.intents()["mvp_live"])


def designs(launch_scope: frozenset[str] | None = None) -> dict[str, AgentSettings | None]:
    full = AgentSettings("task_agent_all", automatable())
    out: dict[str, AgentSettings | None] = {
        "ivr": None,
        "answers_only": AgentSettings("answers_only", mvp()),
        "model_acts_alone": AgentSettings("model_acts_alone", automatable(), decides="model", readback=False),
        "task_agent_all": full,
    }
    if launch_scope is not None:
        out["task_agent_gated"] = replace(full, name="task_agent_gated", scope=launch_scope)
    out |= {
        "no_readback": replace(full, name="no_readback", readback=False),
        "no_step_up": replace(full, name="no_step_up", step_up=False),
        "guardrail_full_response": replace(full, name="guardrail_full_response", guardrail="full"),
        "no_guardrail": replace(full, name="no_guardrail", guardrail="off"),
        "cold_handover": replace(full, name="cold_handover", handover="cold"),
        "no_barge_in": replace(full, name="no_barge_in", barge_in=False),
        "classifier_only": replace(full, name="classifier_only", fallback=False),
        "cascaded_pipeline": replace(full, name="cascaded_pipeline", pipeline="cascaded"),
    }
    return out
