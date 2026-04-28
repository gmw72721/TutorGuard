"""Detailed OpenAI provider hardening tests with mocked HTTP transports."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from app.services.llm.base import LLMRequest
from app.services.llm.http_utils import (
    LLMProviderError,
    LLMProviderErrorCode,
    provider_metadata,
    sanitize_provider_detail,
)
from app.services.llm.openai_provider import OpenAILLMProvider


@pytest.mark.asyncio
async def test_openai_payload_maps_request_to_responses_api_shape() -> None:
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["headers"] = dict(request.headers)
        captured["body"] = json.loads(request.read().decode())
        return httpx.Response(
            200,
            json={"model": "gpt-test", "output_text": '{"ok": true}'},
            request=request,
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(api_key="sk-test", client=client)

    response = await provider.generate(
        LLMRequest(
            system_prompt="Primary system instruction",
            messages=[
                {"role": "developer", "content": "Developer policy"},
                {"role": "system_note", "content": "System note"},
                {"role": "student", "content": "Student asks for help."},
                {"role": "tutor", "content": "Prior tutor response."},
                {"role": "user", "content": "Current question"},
            ],
            model="gpt-test",
            temperature=0.2,
            max_tokens=321,
            response_format={"type": "json_schema", "name": "qa_schema", "schema": {}},
        )
    )
    await client.aclose()

    body = captured["body"]
    assert response.text == '{"ok": true}'
    assert captured["headers"]["authorization"] == "Bearer sk-test"
    assert body["model"] == "gpt-test"
    assert body["max_output_tokens"] == 321
    assert body["temperature"] == 0.2
    assert body["store"] is False
    assert body["text"]["format"]["type"] == "json_schema"
    assert body["text"]["format"]["name"] == "qa_schema"
    assert body["instructions"] == (
        "Primary system instruction\n\nDeveloper policy\n\nSystem note"
    )
    assert body["input"] == [
        {"type": "message", "role": "user", "content": "Student asks for help."},
        {"type": "message", "role": "assistant", "content": "Prior tutor response."},
        {"type": "message", "role": "user", "content": "Current question"},
    ]


@pytest.mark.asyncio
async def test_openai_payload_adds_file_search_tool_and_parses_results() -> None:
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.read().decode())
        return httpx.Response(
            200,
            json={
                "model": "gpt-test",
                "output_text": '{"ok": true}',
                "output": [
                    {
                        "type": "file_search_call",
                        "results": [
                            {
                                "file_id": "file_123",
                                "filename": "notes.txt",
                                "text": "Relevant note snippet.",
                                "score": 0.82,
                            }
                        ],
                    }
                ],
            },
            request=request,
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(api_key="sk-test", client=client)

    response = await provider.generate(
        LLMRequest(
            system_prompt="System",
            messages=[{"role": "user", "content": "Use the notes."}],
            model="gpt-test",
            file_search_enabled=True,
            vector_store_ids=["vs_123"],
            file_search_max_results=2,
            include_file_search_results=True,
        )
    )
    await client.aclose()

    body = captured["body"]
    assert body["tools"] == [
        {"type": "file_search", "vector_store_ids": ["vs_123"], "max_num_results": 2}
    ]
    assert body["include"] == ["file_search_call.results"]
    assert response.metadata["file_search_results_count"] == 1
    assert response.metadata["file_search_results"][0]["file_id"] == "file_123"


@pytest.mark.asyncio
async def test_openai_omits_temperature_for_gpt_5_models() -> None:
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.read().decode())
        return httpx.Response(
            200,
            json={"model": "gpt-5.4-test", "output_text": '{"ok": true}'},
            request=request,
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(api_key="sk-test", client=client)

    response = await provider.generate(
        LLMRequest(
            system_prompt="System",
            messages=[{"role": "user", "content": "Return JSON."}],
            model="gpt-5.4-test",
            temperature=0,
            response_format={"type": "json_object"},
        )
    )
    await client.aclose()

    assert "temperature" not in captured["body"]
    assert response.metadata["temperature_fallback"]


@pytest.mark.asyncio
async def test_openai_extracts_nested_output_text_when_output_text_field_absent() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "gpt-test",
                "output": [
                    {"content": [{"type": "output_text", "text": "part one"}]},
                    {"content": [{"type": "output_text", "text": "part two"}]},
                ],
                "usage": {"total_tokens": 12},
            },
            request=request,
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(api_key="sk-test", client=client)
    response = await provider.generate(_request())
    await client.aclose()

    assert response.text == "part one\npart two"
    assert response.usage == {"total_tokens": 12}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("raised", "expected_code"),
    [
        (
            lambda request: httpx.ConnectError("connection failed", request=request),
            LLMProviderErrorCode.NETWORK_ERROR,
        ),
        (
            lambda request: httpx.ReadTimeout("read timed out", request=request),
            LLMProviderErrorCode.PROVIDER_TIMEOUT,
        ),
        (
            lambda request: httpx.PoolTimeout("pool timed out", request=request),
            LLMProviderErrorCode.PROVIDER_TIMEOUT,
        ),
    ],
)
async def test_openai_retries_network_and_timeout_errors_then_reports_category(
    raised, expected_code: LLMProviderErrorCode
) -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        raise raised(request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(
        api_key="sk-test",
        client=client,
        max_retries=2,
        retry_backoff_seconds=0,
    )

    with pytest.raises(LLMProviderError) as exc_info:
        await provider.generate(_request())
    await client.aclose()

    assert attempts == 3
    assert exc_info.value.code == expected_code
    assert exc_info.value.provider == "openai"
    assert exc_info.value.retryable is True


@pytest.mark.asyncio
async def test_openai_retries_rate_limit_until_exhausted_and_uses_retry_after_zero() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(
            429,
            headers={"retry-after": "0"},
            json={"error": {"message": "rate limited"}},
            request=request,
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(
        api_key="sk-test",
        client=client,
        max_retries=2,
        retry_backoff_seconds=0,
    )

    with pytest.raises(LLMProviderError) as exc_info:
        await provider.generate(_request())
    await client.aclose()

    assert attempts == 3
    assert exc_info.value.code == LLMProviderErrorCode.RATE_LIMITED
    assert exc_info.value.status_code == 429
    assert exc_info.value.retryable is True


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [500, 502, 503, 504])
async def test_openai_retries_upstream_errors_until_exhausted(status_code: int) -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(
            status_code,
            json={"error": {"message": "temporary upstream failure"}},
            request=request,
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(
        api_key="sk-test",
        client=client,
        max_retries=2,
        retry_backoff_seconds=0,
    )

    with pytest.raises(LLMProviderError) as exc_info:
        await provider.generate(_request())
    await client.aclose()

    assert attempts == 3
    assert exc_info.value.code == LLMProviderErrorCode.UPSTREAM_ERROR
    assert exc_info.value.status_code == status_code
    assert exc_info.value.retryable is True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status_code", "body", "expected_code"),
    [
        (400, {"error": {"message": "bad request"}}, LLMProviderErrorCode.BAD_REQUEST),
        (400, {"error": {"code": "model_not_found"}}, LLMProviderErrorCode.MODEL_NOT_AVAILABLE),
        (
            400,
            {"error": {"message": "You do not have access to model gpt-test"}},
            LLMProviderErrorCode.MODEL_NOT_AVAILABLE,
        ),
        (401, {"error": {"message": "bad key"}}, LLMProviderErrorCode.AUTH_FAILED),
        (403, {"error": {"message": "forbidden"}}, LLMProviderErrorCode.AUTH_FAILED),
        (404, {"error": {"message": "missing model"}}, LLMProviderErrorCode.MODEL_NOT_AVAILABLE),
    ],
)
async def test_openai_never_retries_non_retryable_statuses(
    status_code: int, body: dict[str, Any], expected_code: LLMProviderErrorCode
) -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(status_code, json=body, request=request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(
        api_key="sk-test",
        client=client,
        max_retries=3,
        retry_backoff_seconds=0,
    )

    with pytest.raises(LLMProviderError) as exc_info:
        await provider.generate(_request())
    await client.aclose()

    assert attempts == 1
    assert exc_info.value.code == expected_code
    assert exc_info.value.retryable is False


@pytest.mark.asyncio
async def test_openai_error_details_are_sanitized_before_raising() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={
                "error": {
                    "message": (
                        "bad request with Authorization: Bearer sk-secret123 "
                        "and api_key=sk-secret456"
                    )
                }
            },
            request=request,
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(api_key="sk-real-secret", client=client)

    with pytest.raises(LLMProviderError) as exc_info:
        await provider.generate(_request())
    await client.aclose()

    error_text = str(exc_info.value)
    assert "sk-secret123" not in error_text
    assert "sk-secret456" not in error_text
    assert "sk-real-secret" not in error_text
    assert "[REDACTED]" in error_text


@pytest.mark.asyncio
async def test_openai_client_owned_by_provider_is_closed_after_request() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"model": "gpt-test", "output_text": '{"ok": true}'},
            request=request,
        )

    transport = httpx.MockTransport(handler)
    provider = OpenAILLMProvider(
        api_key="sk-test",
        client=None,
        timeout=1,
        max_retries=0,
        retry_backoff_seconds=0,
    )

    original_async_client = httpx.AsyncClient
    created_clients: list[httpx.AsyncClient] = []

    def tracking_client(*args: Any, **kwargs: Any) -> httpx.AsyncClient:
        kwargs["transport"] = transport
        client = original_async_client(*args, **kwargs)
        created_clients.append(client)
        return client

    try:
        httpx.AsyncClient = tracking_client  # type: ignore[method-assign]
        response = await provider.generate(_request())
    finally:
        httpx.AsyncClient = original_async_client  # type: ignore[method-assign]

    assert response.text == '{"ok": true}'
    assert len(created_clients) == 1
    assert created_clients[0].is_closed is True


def test_sanitize_provider_detail_redacts_common_secret_shapes() -> None:
    detail = (
        "Authorization: Bearer sk-abc123 api_key=sk-def456 "
        "'api-key': 'sk-ghi789' regular text"
    )

    sanitized = sanitize_provider_detail(detail)

    assert "sk-abc123" not in sanitized
    assert "sk-def456" not in sanitized
    assert "sk-ghi789" not in sanitized
    assert "regular text" in sanitized


def test_provider_metadata_keeps_only_safe_diagnostic_headers() -> None:
    response = httpx.Response(
        200,
        headers={
            "request-id": "req_123",
            "x-ratelimit-remaining-requests": "42",
            "authorization": "Bearer sk-secret",
            "set-cookie": "secret-cookie",
        },
    )

    metadata = provider_metadata(response)

    assert metadata == {
        "status_code": 200,
        "headers": {
            "request-id": "req_123",
            "x-ratelimit-remaining-requests": "42",
        },
    }


def test_openai_missing_api_key_error_is_structured() -> None:
    with pytest.raises(LLMProviderError) as exc_info:
        OpenAILLMProvider(api_key="")

    assert exc_info.value.code == LLMProviderErrorCode.MISSING_API_KEY
    assert exc_info.value.retryable is False


def _request() -> LLMRequest:
    return LLMRequest(
        system_prompt="System instruction",
        messages=[{"role": "user", "content": "Hello"}],
        model="gpt-test",
        temperature=0,
        max_tokens=100,
        response_format={"type": "json_object"},
        metadata={"task": "tutor_response"},
    )
