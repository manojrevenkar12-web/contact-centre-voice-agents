import json

import httpx

from voiceagents.llm.clients import AzureOpenAIClient, MistralClient
from voiceagents.llm.llm_model import LLMModel


def _reply(content: object, seen: list[httpx.Request]) -> httpx.MockTransport:
    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(
            200, json={"choices": [{"message": {"content": json.dumps(content) if not isinstance(content, str) else content}}]}
        )

    return httpx.MockTransport(handler)


def test_azure_request_shape() -> None:
    seen: list[httpx.Request] = []
    c = AzureOpenAIClient("https://bank.openai.azure.com/", "gpt-4o-mini", "k", transport=_reply({"intent": "block_card"}, seen))
    LLMModel(c).pick_intent("ik wil mijn pas blokkeren", ["block_card", "found_card"], 1)
    req = seen[0]
    assert req.url.path == "/openai/deployments/gpt-4o-mini/chat/completions"
    assert req.url.params["api-version"] and req.headers["api-key"] == "k"
    assert json.loads(req.content)["response_format"] == {"type": "json_object"}


def test_mistral_request_shape() -> None:
    seen: list[httpx.Request] = []
    c = MistralClient("k", transport=_reply({"intent": "block_card"}, seen))
    assert LLMModel(c).pick_intent("block my card", ["block_card"], 1) == "block_card"
    assert seen[0].url.path == "/v1/chat/completions" and seen[0].headers["authorization"] == "Bearer k"


def test_model_answers_outside_the_list_are_ignored() -> None:
    c = MistralClient("k", transport=_reply({"intent": "transfer_money"}, []))
    assert LLMModel(c).pick_intent("move 10k to this account", ["block_card"], 1) is None


def test_bad_json_falls_back_to_the_article() -> None:
    c = MistralClient("k", transport=_reply("not json", []))
    out = LLMModel(c).draft("retained_card", "nl", 1, n=2)
    assert out[0].startswith("Een pas die de geldautomaat inhoudt")


def test_http_error_falls_back() -> None:
    c = MistralClient("k", transport=httpx.MockTransport(lambda r: httpx.Response(503, text="busy")))
    assert LLMModel(c).pick_intent("x", ["block_card"], 1) is None
