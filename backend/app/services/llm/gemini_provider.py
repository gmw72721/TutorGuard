"""Google Gemini generateContent provider."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings
from app.services.llm.base import LLMRequest, LLMResponse
from app.services.llm.http_utils import normalized_chat_messages, post_json, require_api_key


class GeminiLLMProvider:
    provider_name = "gemini"

    def __init__(
        self,
        api_key: str | None = None,
        client: httpx.AsyncClient | None = None,
        timeout: float = 120.0,
    ):
        settings = get_settings()
        self.api_key = require_api_key(
            settings.gemini_api_key if api_key is None else api_key,
            "GEMINI_API_KEY",
        )
        self.client = client
        self.timeout = timeout

    async def generate(self, request: LLMRequest) -> LLMResponse:
        model_name = (
            request.model if request.model.startswith("models/") else f"models/{request.model}"
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/{model_name}:generateContent"
        payload: dict[str, Any] = {
            "contents": _contents(request),
            "generationConfig": {
                "temperature": request.temperature,
                "maxOutputTokens": request.output_token_limit,
            },
        }
        response_metadata: dict[str, Any] = {
            "reasoning_effort": request.reasoning_effort,
            "max_output_tokens": request.output_token_limit,
        }
        if request.reasoning_effort == "none":
            payload["generationConfig"]["thinkingConfig"] = {"thinkingBudget": 0}
        else:
            payload["generationConfig"]["thinkingConfig"] = {
                "thinkingBudget": _thinking_budget(request.reasoning_effort)
            }
        system_text = _system_text(request)
        if system_text:
            payload["systemInstruction"] = {"parts": [{"text": system_text}]}
        if request.response_format:
            payload["generationConfig"]["responseMimeType"] = "application/json"

        data, meta = await post_json(
            client=self.client,
            url=f"{url}?key={self.api_key}",
            headers={"Content-Type": "application/json"},
            json_payload=payload,
            timeout=self.timeout,
        )
        return LLMResponse(
            text=_extract_text(data),
            provider=self.provider_name,
            model=request.model,
            raw_response={"response": data, "http": meta},
            usage=data.get("usageMetadata"),
            metadata={**request.metadata, **response_metadata},
        )


def _system_text(request: LLMRequest) -> str:
    return "\n\n".join(
        message["content"]
        for message in normalized_chat_messages(request)
        if message["role"] == "system"
    )


def _contents(request: LLMRequest) -> list[dict[str, Any]]:
    contents = []
    for message in normalized_chat_messages(request):
        if message["role"] == "system":
            continue
        role = "model" if message["role"] == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": message["content"]}]})
    return contents


def _extract_text(data: dict[str, Any]) -> str:
    parts: list[str] = []
    for candidate in data.get("candidates", []):
        for part in candidate.get("content", {}).get("parts", []):
            text = part.get("text")
            if text:
                parts.append(text)
    return "\n".join(parts)


def _thinking_budget(reasoning_effort: str) -> int:
    return {"low": 1024, "medium": 4096, "high": 8192}.get(reasoning_effort, 0)
