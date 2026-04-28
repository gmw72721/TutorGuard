"""xAI chat completions provider."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings
from app.services.llm.base import LLMRequest, LLMResponse
from app.services.llm.http_utils import normalized_chat_messages, post_json, require_api_key


class XAILLMProvider:
    provider_name = "xai"
    endpoint = "https://api.x.ai/v1/chat/completions"

    def __init__(
        self,
        api_key: str | None = None,
        client: httpx.AsyncClient | None = None,
        timeout: float = 3600.0,
    ):
        settings = get_settings()
        self.api_key = require_api_key(
            settings.xai_api_key if api_key is None else api_key,
            "XAI_API_KEY",
        )
        self.client = client
        self.timeout = timeout

    async def generate(self, request: LLMRequest) -> LLMResponse:
        payload = {
            "model": request.model,
            "messages": normalized_chat_messages(request),
            "temperature": request.temperature,
            "max_tokens": request.output_token_limit,
        }
        response_metadata: dict[str, Any] = {
            "reasoning_effort": request.reasoning_effort,
            "max_output_tokens": request.output_token_limit,
        }
        if request.reasoning_effort == "none":
            response_metadata["reasoning_effort_fallback"] = (
                "none requested; xAI adapter enforces output-token limit only"
            )
        else:
            response_metadata["reasoning_effort_fallback"] = (
                "reasoning effort preserved in metadata; xAI adapter enforces output-token limit"
            )
        data, meta = await post_json(
            client=self.client,
            url=self.endpoint,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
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


def _extract_text(data: dict[str, Any]) -> str:
    choices = data.get("choices") or []
    if not choices:
        return ""
    content = choices[0].get("message", {}).get("content", "")
    if isinstance(content, list):
        return "\n".join(part.get("text", "") for part in content if isinstance(part, dict))
    return str(content)
