"""Anthropic Messages API provider."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings
from app.services.llm.base import LLMRequest, LLMResponse
from app.services.llm.http_utils import normalized_chat_messages, post_json, require_api_key


class AnthropicLLMProvider:
    provider_name = "anthropic"
    endpoint = "https://api.anthropic.com/v1/messages"

    def __init__(
        self,
        api_key: str | None = None,
        client: httpx.AsyncClient | None = None,
        timeout: float = 120.0,
    ):
        settings = get_settings()
        self.api_key = require_api_key(
            settings.anthropic_api_key if api_key is None else api_key,
            "ANTHROPIC_API_KEY",
        )
        self.client = client
        self.timeout = timeout

    async def generate(self, request: LLMRequest) -> LLMResponse:
        payload = {
            "model": request.model,
            "max_tokens": request.output_token_limit,
            "temperature": request.temperature,
            "system": _system_text(request),
            "messages": _messages(request),
        }
        response_metadata: dict[str, Any] = {
            "reasoning_effort": request.reasoning_effort,
            "max_output_tokens": request.output_token_limit,
        }
        if request.reasoning_effort == "none":
            response_metadata["reasoning_effort_fallback"] = (
                "none requested; omitted native thinking parameter"
            )
        else:
            payload["thinking"] = {
                "type": "enabled",
                "budget_tokens": _thinking_budget(request.reasoning_effort),
            }
        data, meta = await post_json(
            client=self.client,
            url=self.endpoint,
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json_payload=payload,
            timeout=self.timeout,
        )
        return LLMResponse(
            text=_extract_text(data),
            provider=self.provider_name,
            model=str(data.get("model") or request.model),
            raw_response={"response": data, "http": meta},
            usage=data.get("usage"),
            metadata={**request.metadata, **response_metadata},
        )


def _system_text(request: LLMRequest) -> str:
    return "\n\n".join(
        message["content"]
        for message in normalized_chat_messages(request)
        if message["role"] == "system"
    )


def _messages(request: LLMRequest) -> list[dict[str, str]]:
    messages = []
    for message in normalized_chat_messages(request):
        if message["role"] == "system":
            continue
        role = "assistant" if message["role"] == "assistant" else "user"
        messages.append({"role": role, "content": message["content"]})
    return messages


def _extract_text(data: dict[str, Any]) -> str:
    parts = [
        item.get("text", "")
        for item in data.get("content", [])
        if item.get("type") == "text" and item.get("text")
    ]
    return "\n".join(parts)


def _thinking_budget(reasoning_effort: str) -> int:
    return {"low": 1024, "medium": 4096, "high": 8192}.get(reasoning_effort, 1024)
