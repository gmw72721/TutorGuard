"""Shared HTTP provider helpers."""

from __future__ import annotations

import asyncio
import json
import re
import time
from email.utils import parsedate_to_datetime
from enum import StrEnum
from typing import Any

import httpx

from app.services.llm.base import LLMRequest


class LLMProviderErrorCode(StrEnum):
    MISSING_API_KEY = "missing_api_key"
    AUTH_FAILED = "auth_failed"
    RATE_LIMITED = "rate_limited"
    MODEL_NOT_AVAILABLE = "model_not_available"
    PROVIDER_TIMEOUT = "provider_timeout"
    MALFORMED_RESPONSE = "malformed_response"
    BAD_REQUEST = "bad_request"
    UPSTREAM_ERROR = "upstream_error"
    NETWORK_ERROR = "network_error"


class LLMProviderError(RuntimeError):
    """Raised when a real provider cannot complete a request."""

    def __init__(
        self,
        message: str,
        *,
        code: LLMProviderErrorCode | str = LLMProviderErrorCode.NETWORK_ERROR,
        provider: str | None = None,
        status_code: int | None = None,
        retryable: bool = False,
    ):
        super().__init__(sanitize_provider_detail(message))
        self.code = LLMProviderErrorCode(code)
        self.provider = provider
        self.status_code = status_code
        self.retryable = retryable


def require_api_key(value: str | None, env_name: str) -> str:
    if not value:
        raise LLMProviderError(
            f"{env_name} is required for this provider.",
            code=LLMProviderErrorCode.MISSING_API_KEY,
        )
    return value


def normalized_chat_messages(request: LLMRequest) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = []
    if request.system_prompt:
        messages.append({"role": "system", "content": request.system_prompt})

    for message in request.messages:
        role = _normalize_role(message.get("role", "user"))
        content = message.get("content", "")
        if not content:
            continue
        if role == "system":
            if messages and messages[0]["role"] == "system":
                messages[0]["content"] += f"\n\n{content}"
            else:
                messages.insert(0, {"role": "system", "content": content})
        else:
            messages.append({"role": role, "content": content})
    return messages


def provider_metadata(response: httpx.Response) -> dict[str, Any]:
    return {
        "status_code": response.status_code,
        "headers": {
            key: value
            for key, value in response.headers.items()
            if key.lower().startswith(("x-ratelimit", "request-id", "anthropic-ratelimit"))
        },
    }


async def post_json(
    *,
    client: httpx.AsyncClient | None,
    url: str,
    headers: dict[str, str],
    json_payload: dict[str, Any],
    timeout: float,
    provider: str = "provider",
    max_retries: int = 0,
    retry_backoff_seconds: float = 0.5,
) -> tuple[dict[str, Any], dict[str, Any]]:
    owns_client = client is None
    active_client = client or httpx.AsyncClient(timeout=timeout)
    try:
        for attempt in range(max_retries + 1):
            try:
                response = await active_client.post(url, headers=headers, json=json_payload)
                response.raise_for_status()
                try:
                    return response.json(), provider_metadata(response)
                except json.JSONDecodeError as exc:
                    raise LLMProviderError(
                        f"{provider} returned a malformed JSON response.",
                        code=LLMProviderErrorCode.MALFORMED_RESPONSE,
                        provider=provider,
                        status_code=response.status_code,
                    ) from exc
            except httpx.HTTPStatusError as exc:
                error = _provider_error_for_status(provider, exc.response)
                if not _should_retry_error(error, attempt, max_retries):
                    raise error from exc
                await _sleep_before_retry(
                    exc.response,
                    attempt=attempt,
                    backoff_seconds=retry_backoff_seconds,
                )
            except httpx.TimeoutException as exc:
                error = LLMProviderError(
                    f"{provider} request timed out.",
                    code=LLMProviderErrorCode.PROVIDER_TIMEOUT,
                    provider=provider,
                    retryable=True,
                )
                if not _should_retry_error(error, attempt, max_retries):
                    raise error from exc
                await _sleep_before_retry(
                    None,
                    attempt=attempt,
                    backoff_seconds=retry_backoff_seconds,
                )
            except httpx.HTTPError as exc:
                error = LLMProviderError(
                    f"{provider} network request failed.",
                    code=LLMProviderErrorCode.NETWORK_ERROR,
                    provider=provider,
                    retryable=True,
                )
                if not _should_retry_error(error, attempt, max_retries):
                    raise error from exc
                await _sleep_before_retry(
                    None,
                    attempt=attempt,
                    backoff_seconds=retry_backoff_seconds,
                )
        raise LLMProviderError(
            f"{provider} request failed without a provider response.",
            code=LLMProviderErrorCode.NETWORK_ERROR,
            provider=provider,
        )
    finally:
        if owns_client:
            await active_client.aclose()


def _normalize_role(role: str) -> str:
    if role in {"assistant", "tutor", "model"}:
        return "assistant"
    if role in {"system", "developer", "system_note"}:
        return "system"
    return "user"


def _safe_error_text(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return sanitize_provider_detail(response.text[:500])
    return sanitize_provider_detail(str(body)[:500])


def _provider_error_for_status(provider: str, response: httpx.Response) -> LLMProviderError:
    status_code = response.status_code
    detail = _safe_error_text(response)

    if status_code == 429:
        return LLMProviderError(
            f"{provider} rate limit exceeded. Retry later.",
            code=LLMProviderErrorCode.RATE_LIMITED,
            provider=provider,
            status_code=status_code,
            retryable=True,
        )
    if status_code in {500, 502, 503, 504}:
        return LLMProviderError(
            f"{provider} upstream error ({status_code}). Retry later.",
            code=LLMProviderErrorCode.UPSTREAM_ERROR,
            provider=provider,
            status_code=status_code,
            retryable=True,
        )
    if status_code == 404 or _looks_like_model_error(detail):
        return LLMProviderError(
            f"{provider} model was not found or is not enabled for this account.",
            code=LLMProviderErrorCode.MODEL_NOT_AVAILABLE,
            provider=provider,
            status_code=status_code,
        )
    if status_code in {401, 403}:
        return LLMProviderError(
            f"{provider} authentication or account permission failed.",
            code=LLMProviderErrorCode.AUTH_FAILED,
            provider=provider,
            status_code=status_code,
        )
    if status_code == 400:
        return LLMProviderError(
            f"{provider} rejected the request as malformed or unsupported: {detail}",
            code=LLMProviderErrorCode.BAD_REQUEST,
            provider=provider,
            status_code=status_code,
        )
    return LLMProviderError(
        f"{provider} request failed with status {status_code}: {detail}",
        code=LLMProviderErrorCode.UPSTREAM_ERROR,
        provider=provider,
        status_code=status_code,
        retryable=status_code >= 500,
    )


def _should_retry_error(
    error: LLMProviderError,
    attempt: int,
    max_retries: int,
) -> bool:
    return error.retryable and attempt < max_retries


async def _sleep_before_retry(
    response: httpx.Response | None,
    *,
    attempt: int,
    backoff_seconds: float,
) -> None:
    delay = _retry_after_seconds(response) if response is not None else None
    if delay is None:
        delay = backoff_seconds * (2**attempt)
    if delay > 0:
        await asyncio.sleep(delay)


def _retry_after_seconds(response: httpx.Response | None) -> float | None:
    if response is None:
        return None
    retry_after = response.headers.get("retry-after")
    if not retry_after:
        return None
    try:
        return max(0.0, float(retry_after))
    except ValueError:
        pass
    try:
        retry_at = parsedate_to_datetime(retry_after)
    except (TypeError, ValueError):
        return None
    return max(0.0, retry_at.timestamp() - time.time())


def _looks_like_model_error(detail: str) -> bool:
    lowered = detail.lower()
    return "model_not_found" in lowered or (
        "model" in lowered and ("not found" in lowered or "not have access" in lowered)
    )


def sanitize_provider_detail(value: str) -> str:
    redacted = re.sub(r"Bearer\s+[\w.\-]+", "Bearer [REDACTED]", value, flags=re.IGNORECASE)
    redacted = re.sub(r"sk-[A-Za-z0-9_\-]+", "sk-[REDACTED]", redacted)
    redacted = re.sub(
        r"(?i)(api[_-]?key['\"]?\s*[:=]\s*['\"]?)[^'\"\s,}]+",
        r"\1[REDACTED]",
        redacted,
    )
    return redacted
