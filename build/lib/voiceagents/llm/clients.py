"""Chat clients for the two model providers the bank can use: Azure OpenAI and Mistral (La Plateforme or a
self-hosted deployment with the same API). Both take an httpx transport so tests never touch the network."""

from __future__ import annotations

import os
from typing import Any, Protocol

import httpx


class ChatClient(Protocol):
    def complete(self, messages: list[dict[str, str]], json_mode: bool = True) -> str: ...


class LLMError(RuntimeError):
    pass


def _content(resp: httpx.Response) -> str:
    if resp.status_code >= 400:
        raise LLMError(f"{resp.status_code}: {resp.text[:200]}")
    body: dict[str, Any] = resp.json()
    try:
        return str(body["choices"][0]["message"]["content"])
    except (KeyError, IndexError) as e:
        raise LLMError(f"unexpected response: {body}") from e


class AzureOpenAIClient:
    def __init__(
        self,
        endpoint: str,
        deployment: str,
        api_key: str,
        api_version: str = "2024-10-21",
        timeout_s: float = 8.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.url = f"{endpoint.rstrip('/')}/openai/deployments/{deployment}/chat/completions"
        self.params = {"api-version": api_version}
        self.http = httpx.Client(headers={"api-key": api_key}, timeout=timeout_s, transport=transport)

    def complete(self, messages: list[dict[str, str]], json_mode: bool = True) -> str:
        body: dict[str, Any] = {"messages": messages, "temperature": 0.2}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        return _content(self.http.post(self.url, params=self.params, json=body))


class MistralClient:
    def __init__(
        self,
        api_key: str,
        model: str = "mistral-small-latest",
        base_url: str = "https://api.mistral.ai",
        timeout_s: float = 8.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.url = f"{base_url.rstrip('/')}/v1/chat/completions"
        self.model = model
        self.http = httpx.Client(headers={"Authorization": f"Bearer {api_key}"}, timeout=timeout_s, transport=transport)

    def complete(self, messages: list[dict[str, str]], json_mode: bool = True) -> str:
        body: dict[str, Any] = {"model": self.model, "messages": messages, "temperature": 0.2}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        return _content(self.http.post(self.url, json=body))


def from_env() -> ChatClient | None:
    """VOICEAGENTS_LLM=azure|mistral picks a provider; anything else keeps the offline simulated model."""
    kind = os.environ.get("VOICEAGENTS_LLM", "").lower()
    if kind == "azure":
        return AzureOpenAIClient(
            os.environ["AZURE_OPENAI_ENDPOINT"], os.environ["AZURE_OPENAI_DEPLOYMENT"], os.environ["AZURE_OPENAI_API_KEY"]
        )
    if kind == "mistral":
        return MistralClient(os.environ["MISTRAL_API_KEY"], os.environ.get("MISTRAL_MODEL", "mistral-small-latest"))
    return None
