"""OpenAI Responses API provider."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings
from app.services.llm.base import LLMRequest, LLMResponse
from app.services.llm.http_utils import (
    LLMProviderError,
    LLMProviderErrorCode,
    normalized_chat_messages,
    post_json,
    require_api_key,
)


class OpenAILLMProvider:
    provider_name = "openai"
    endpoint = "https://api.openai.com/v1/responses"

    def __init__(
        self,
        api_key: str | None = None,
        client: httpx.AsyncClient | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        retry_backoff_seconds: float | None = None,
    ):
        settings = get_settings()
        self.api_key = require_api_key(
            settings.openai_api_key if api_key is None else api_key,
            "OPENAI_API_KEY",
        )
        self.client = client
        self.timeout = timeout if timeout is not None else settings.openai_timeout_seconds
        self.max_retries = (
            max_retries if max_retries is not None else settings.openai_max_retries
        )
        self.retry_backoff_seconds = (
            retry_backoff_seconds
            if retry_backoff_seconds is not None
            else settings.openai_retry_backoff_seconds
        )

    async def generate(self, request: LLMRequest) -> LLMResponse:
        payload: dict[str, Any] = {
            "model": request.model,
            "instructions": _system_text(request),
            "input": _responses_input(request),
            "max_output_tokens": request.output_token_limit,
            "store": False,
        }
        provider_metadata: dict[str, Any] = {
            "reasoning_effort": request.reasoning_effort,
            "max_output_tokens": request.output_token_limit,
        }
        if request.file_search_enabled and request.vector_store_ids:
            payload["tools"] = [
                {
                    "type": "file_search",
                    "vector_store_ids": request.vector_store_ids,
                    "max_num_results": request.file_search_max_results,
                }
            ]
            provider_metadata["file_search_enabled"] = True
            provider_metadata["vector_store_ids"] = request.vector_store_ids
            provider_metadata["file_search_max_results"] = request.file_search_max_results
            if request.include_file_search_results:
                payload["include"] = ["file_search_call.results"]
        if request.file_search_enabled and not request.vector_store_ids:
            provider_metadata["file_search_enabled"] = False
            provider_metadata["file_search_skipped_reason"] = "no_vector_store_ids"
        if request.reasoning_effort == "none":
            provider_metadata["reasoning_effort_fallback"] = (
                "none requested; omitted native reasoning parameter"
            )
        else:
            payload["reasoning"] = {"effort": request.reasoning_effort}
        if request.temperature is not None and _supports_temperature(request.model):
            payload["temperature"] = request.temperature
        elif request.temperature is not None:
            provider_metadata["temperature_fallback"] = (
                "temperature requested; omitted for model that does not support it"
            )
        if request.response_format:
            payload["text"] = {"format": _response_format(request.response_format)}

        data, meta = await post_json(
            client=self.client,
            url=self.endpoint,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json_payload=payload,
            timeout=self.timeout,
            provider=self.provider_name,
            max_retries=self.max_retries,
            retry_backoff_seconds=self.retry_backoff_seconds,
        )
        text = _extract_response_text(data)
        file_search_results = _extract_file_search_results(data)
        if file_search_results:
            provider_metadata["file_search_results"] = file_search_results
            provider_metadata["file_search_results_count"] = len(file_search_results)
        else:
            provider_metadata["file_search_results_count"] = 0
        if not text.strip():
            raise LLMProviderError(
                "openai returned a malformed response without output text.",
                code=LLMProviderErrorCode.MALFORMED_RESPONSE,
                provider=self.provider_name,
            )
        return LLMResponse(
            text=text,
            provider=self.provider_name,
            model=str(data.get("model") or request.model),
            raw_response={"response": data, "http": meta},
            usage=data.get("usage"),
            metadata={**request.metadata, **provider_metadata},
        )


def _system_text(request: LLMRequest) -> str:
    messages = normalized_chat_messages(request)
    return "\n\n".join(message["content"] for message in messages if message["role"] == "system")


def _responses_input(request: LLMRequest) -> list[dict[str, Any]]:
    items = []
    for message in normalized_chat_messages(request):
        if message["role"] == "system":
            continue
        items.append({"type": "message", "role": message["role"], "content": message["content"]})
    return items


def _extract_response_text(data: dict[str, Any]) -> str:
    if isinstance(data.get("output_text"), str):
        return data["output_text"]
    parts: list[str] = []
    for item in data.get("output", []):
        for content in item.get("content", []):
            text = content.get("text")
            if text:
                parts.append(text)
    return "\n".join(parts)


def _extract_file_search_results(data: dict[str, Any]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for item in data.get("output", []) or []:
        if item.get("type") != "file_search_call":
            continue
        for result in item.get("results") or []:
            snippet = result.get("text") or result.get("snippet") or result.get("content") or ""
            if isinstance(snippet, list):
                snippet = " ".join(
                    str(part.get("text") or "") for part in snippet if isinstance(part, dict)
                )
            results.append(
                {
                    "file_id": result.get("file_id") or result.get("id"),
                    "filename": result.get("filename"),
                    "snippet": str(snippet)[:800],
                    "score": result.get("score"),
                    "attributes": result.get("attributes") or {},
                }
            )
    return results


def _response_format(response_format: dict[str, Any]) -> dict[str, Any]:
    if response_format.get("type") == "json_schema":
        return response_format
    return {"type": "json_object"}


def _supports_temperature(model: str) -> bool:
    normalized = model.lower()
    return not normalized.startswith("gpt-5")
