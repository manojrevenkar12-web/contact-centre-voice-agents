"""Each design or ablation should move the metric it exists for (small sample, same calls for all)."""

import pytest

from voiceagents.lab.designs import designs
from voiceagents.lab.experiments import summarise
from voiceagents.lab.simulate import run_call
from voiceagents.world.calls import make_call

N = 700


@pytest.fixture(scope="module")
def results() -> dict[str, dict[str, float]]:
    out = {}
    names = (
        "task_agent_all",
        "model_acts_alone",
        "no_readback",
        "no_guardrail",
        "guardrail_full_response",
        "cascaded_pipeline",
        "cold_handover",
        "no_barge_in",
    )
    for name in names:
        cfg = designs()[name]
        assert cfg is not None
        out[name] = summarise([run_call(make_call(77, i), cfg) for i in range(N)])
    return out


def test_model_acting_alone_makes_more_wrong_money_actions(results: dict[str, dict[str, float]]) -> None:
    assert results["model_acts_alone"]["wrong_money_per_1k"] > 3 * max(results["task_agent_all"]["wrong_money_per_1k"], 1.0)


def test_read_back_prevents_wrong_actions(results: dict[str, dict[str, float]]) -> None:
    assert results["no_readback"]["wrong_money_per_1k"] + results["no_readback"]["wrong_other_per_1k"] > (
        results["task_agent_all"]["wrong_money_per_1k"] + results["task_agent_all"]["wrong_other_per_1k"]
    )


def test_guardrail_trades_risk_for_a_little_latency(results: dict[str, dict[str, float]]) -> None:
    assert results["no_guardrail"]["spoken_violations_per_1k"] >= results["task_agent_all"]["spoken_violations_per_1k"]
    assert results["guardrail_full_response"]["answer_silence_p95_ms"] > results["task_agent_all"]["answer_silence_p95_ms"]


def test_cascaded_pipeline_is_slower(results: dict[str, dict[str, float]]) -> None:
    assert results["cascaded_pipeline"]["silence_p95_ms"] > results["task_agent_all"]["silence_p95_ms"] + 400


def test_warm_handover_saves_minutes(results: dict[str, dict[str, float]]) -> None:
    assert results["cold_handover"]["human_min_per_call"] > results["task_agent_all"]["human_min_per_call"]


def test_without_barge_in_callers_get_talked_over(results: dict[str, dict[str, float]]) -> None:
    assert results["no_barge_in"]["talked_over_per_1k"] > 0 == results["task_agent_all"]["talked_over_per_1k"]
