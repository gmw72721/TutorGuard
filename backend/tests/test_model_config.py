"""Model config and provider tests."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.routes import model_config as model_config_routes
from app.api.routes import providers as provider_routes
from app.main import app
from app.schemas.model_config import ModelTask
from app.services.llm.anthropic_provider import AnthropicLLMProvider
from app.services.llm.base import LLMRequest
from app.services.llm.factory import SUPPORTED_LLM_PROVIDERS, get_llm_provider
from app.services.llm.gemini_provider import GeminiLLMProvider
from app.services.llm.http_utils import LLMProviderError, LLMProviderErrorCode
from app.services.llm.mock import MockLLMProvider
from app.services.llm.openai_provider import OpenAILLMProvider
from app.services.llm.task_smoke_test import _parse_json_response, run_llm_task_smoke_test
from app.services.llm.xai_provider import XAILLMProvider


def test_provider_factory_returns_mock() -> None:
    assert isinstance(get_llm_provider("mock"), MockLLMProvider)
    assert "openai" in SUPPORTED_LLM_PROVIDERS


def test_provider_list_endpoint() -> None:
    client = TestClient(app)

    response = client.get("/api/v1/providers")

    assert response.status_code == 200
    body = response.json()
    assert body["llm_providers"] == ["mock", "openai", "anthropic", "gemini", "xai"]
    assert body["tasks"] == ["tutor_response", "control_generator"]


def test_provider_smoke_test_endpoint_uses_mock() -> None:
    client = TestClient(app)

    response = client.post("/api/v1/providers/test-llm?provider=mock&model=mock-tutor")

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["task"] == "tutor_response"
    assert body["parsed_fields"] == ["intent_analysis", "draft_tutor_response"]


def test_provider_smoke_test_endpoint_parses_mock_control_generator() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/v1/providers/test-llm"
        "?provider=mock&model=mock-control-generator&task=control_generator"
    )

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert "detected_question_type" in body["parsed_fields"]
    assert "controls" in body["parsed_fields"]


def test_provider_smoke_test_endpoint_returns_structured_error_code(monkeypatch) -> None:
    class FailingProvider:
        provider_name = "openai"

        async def generate(self, request: LLMRequest):
            raise LLMProviderError(
                "openai rate limit exceeded",
                code=LLMProviderErrorCode.RATE_LIMITED,
                provider="openai",
                status_code=429,
                retryable=True,
            )

    monkeypatch.setattr(provider_routes, "get_llm_provider", lambda provider: FailingProvider())
    client = TestClient(app)

    response = client.post(
        "/api/v1/providers/test-llm?provider=openai&model=gpt-test&task=tutor_response"
    )

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is False
    assert body["error_code"] == "rate_limited"
    assert body["message"] == "openai rate limit exceeded"


def test_model_config_test_task_parses_mock_tutor_response(client) -> None:
    response = client.post(
        "/api/v1/model-config/test-task",
        json={
            "task": "tutor_response",
            "prompt": "I am stuck solving 2x + 4 = 12. What should I try first?",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["provider"] == "mock"
    assert body["parsed_fields"] == ["intent_analysis", "draft_tutor_response"]


def test_model_config_defaults_include_four_level_reasoning_policy(client) -> None:
    response = client.get("/api/v1/model-config")

    assert response.status_code == 200
    body = response.json()
    assert set(body) >= {"tutor_response_provider", "tutor_response_model"}
    assert body["reasoning_policy"]["level_1_effort"] == "none"
    assert body["reasoning_policy"]["level_2_effort"] == "low"
    assert body["reasoning_policy"]["level_3_effort"] == "medium"
    assert body["reasoning_policy"]["level_4_effort"] == "high"
    assert set(body["reasoning_policy"]) >= {"level_1_effort", "level_4_effort"}
    assert body["reasoning_policy"]["control_generation_effort"] == "high"
    assert body["reasoning_policy"]["skip_llm_for_obvious_answer_seeking"] is True


def test_model_config_test_task_parses_mock_control_generator(client) -> None:
    response = client.post(
        "/api/v1/model-config/test-task",
        json={
            "task": "control_generator",
            "prompt": "Solve 2x + 4 = 12 for x.",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["provider"] == "mock"
    assert "detected_question_type" in body["parsed_fields"]
    assert len(body["parsed_response"]["controls"]) >= 3


def test_model_config_test_task_endpoint_returns_structured_error_code(
    client, monkeypatch
) -> None:
    class FailingProvider:
        provider_name = "openai"

        async def generate(self, request: LLMRequest):
            raise LLMProviderError(
                "openai authentication or account permission failed",
                code=LLMProviderErrorCode.AUTH_FAILED,
                provider="openai",
                status_code=401,
            )

    client.put(
        "/api/v1/model-config",
        json={
            "tutor_response_provider": "openai",
            "tutor_response_model": "gpt-test",
            "control_generator_provider": "openai",
            "control_generator_model": "gpt-test",
        },
    )
    monkeypatch.setattr(
        model_config_routes, "get_llm_provider", lambda provider: FailingProvider()
    )

    response = client.post(
        "/api/v1/model-config/test-task",
        json={"task": "tutor_response", "prompt": "Smoke test"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is False
    assert body["provider"] == "openai"
    assert body["error_code"] == "auth_failed"


def test_task_smoke_test_parser_accepts_markdown_fenced_json() -> None:
    assert _parse_json_response('```json\n{"ok": true}\n```') == {"ok": True}


def test_task_smoke_test_parser_extracts_json_object_from_provider_preamble() -> None:
    assert _parse_json_response('Here is the JSON:\n{"ok": true}\nThanks.') == {"ok": True}


@pytest.mark.asyncio
async def test_openai_provider_posts_to_responses_api() -> None:
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers["authorization"]
        captured["json"] = request.read().decode()
        return httpx.Response(
            200,
            json={
                "model": "gpt-test",
                "output_text": '{"ok": true}',
                "usage": {"input_tokens": 1, "output_tokens": 2},
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(api_key="sk-test", client=client)
    response = await provider.generate(_request("gpt-test"))
    await client.aclose()

    assert captured["url"] == "https://api.openai.com/v1/responses"
    assert captured["auth"] == "Bearer sk-test"
    assert response.text == '{"ok": true}'
    assert response.usage == {"input_tokens": 1, "output_tokens": 2}


@pytest.mark.asyncio
async def test_openai_provider_maps_reasoning_effort_when_supported() -> None:
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["json"] = json.loads(request.read().decode())
        return httpx.Response(
            200,
            json={"model": "gpt-test", "output_text": '{"ok": true}'},
            request=request,
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(api_key="sk-test", client=client)
    await provider.generate(
        LLMRequest(
            system_prompt="system",
            messages=[{"role": "user", "content": "hello"}],
            model="gpt-test",
            max_output_tokens=400,
            reasoning_effort="medium",
        )
    )
    await client.aclose()

    assert captured["json"]["max_output_tokens"] == 400
    assert captured["json"]["reasoning"] == {"effort": "medium"}


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [429, 500, 502, 503, 504])
async def test_openai_provider_retries_transient_failures(status_code: int) -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(
                status_code,
                json={"error": {"message": "temporary provider failure"}},
                request=request,
            )
        return httpx.Response(
            200,
            json={"model": "gpt-test", "output_text": '{"ok": true}'},
            request=request,
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(
        api_key="sk-test",
        client=client,
        max_retries=1,
        retry_backoff_seconds=0,
    )
    response = await provider.generate(_request("gpt-test"))
    await client.aclose()

    assert attempts == 2
    assert response.text == '{"ok": true}'


@pytest.mark.asyncio
async def test_openai_provider_retries_timeout() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise httpx.TimeoutException("timed out", request=request)
        return httpx.Response(
            200,
            json={"model": "gpt-test", "output_text": '{"ok": true}'},
            request=request,
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(
        api_key="sk-test",
        client=client,
        max_retries=1,
        retry_backoff_seconds=0,
    )
    response = await provider.generate(_request("gpt-test"))
    await client.aclose()

    assert attempts == 2
    assert response.text == '{"ok": true}'


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status_code", "expected_code"),
    [
        (400, LLMProviderErrorCode.BAD_REQUEST),
        (401, LLMProviderErrorCode.AUTH_FAILED),
        (403, LLMProviderErrorCode.AUTH_FAILED),
        (404, LLMProviderErrorCode.MODEL_NOT_AVAILABLE),
    ],
)
async def test_openai_provider_does_not_retry_non_retryable_errors(
    status_code: int,
    expected_code: LLMProviderErrorCode,
) -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(
            status_code,
            json={"error": {"message": "provider rejected request"}},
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
        await provider.generate(_request("gpt-test"))
    await client.aclose()

    assert attempts == 1
    assert exc_info.value.code == expected_code
    assert exc_info.value.retryable is False


@pytest.mark.asyncio
async def test_openai_provider_reports_model_not_available_from_error_body() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(
            400,
            json={"error": {"code": "model_not_found", "message": "model is not available"}},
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
        await provider.generate(_request("gpt-missing"))
    await client.aclose()

    assert attempts == 1
    assert exc_info.value.code == LLMProviderErrorCode.MODEL_NOT_AVAILABLE


@pytest.mark.asyncio
async def test_openai_provider_reports_malformed_json_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="not json", request=request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(api_key="sk-test", client=client)
    with pytest.raises(LLMProviderError) as exc_info:
        await provider.generate(_request("gpt-test"))
    await client.aclose()

    assert exc_info.value.code == LLMProviderErrorCode.MALFORMED_RESPONSE


@pytest.mark.asyncio
async def test_openai_provider_reports_missing_output_text() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"model": "gpt-test", "output": []}, request=request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(api_key="sk-test", client=client)
    with pytest.raises(LLMProviderError) as exc_info:
        await provider.generate(_request("gpt-test"))
    await client.aclose()

    assert exc_info.value.code == LLMProviderErrorCode.MALFORMED_RESPONSE


@pytest.mark.asyncio
async def test_openai_task_smoke_test_parses_tutor_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.read().decode())
        assert body["text"]["format"]["type"] == "json_schema"
        assert body["text"]["format"]["name"] == "tutorguard_tutor_response"
        input_text = body["input"][0]["content"]
        assert "json" in input_text.lower()
        return httpx.Response(
            200,
            json={
                "model": "gpt-test",
                "output_text": json.dumps(
                    {
                        "intent_analysis": {
                            "intent": "learning_help",
                            "confidence": 0.91,
                            "evidence": ["Student asks for guidance."],
                            "student_goal_summary": "The student wants learning help.",
                            "risk_level": "low",
                            "recommended_help_level_adjustment": {
                                "should_downgrade": False,
                                "recommended_level": None,
                                "reason": None,
                            },
                            "policy_notes": [],
                        },
                        "draft_tutor_response": "Start by isolating the variable term.",
                    }
                ),
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(api_key="sk-test", client=client)
    result = await run_llm_task_smoke_test(
        provider=provider,
        model="gpt-test",
        task=ModelTask.tutor_response,
        prompt="I am stuck solving 2x + 4 = 12. What should I try first?",
    )
    await client.aclose()

    assert result.ok is True
    assert result.provider == "openai"
    assert result.parsed_fields == ["intent_analysis", "draft_tutor_response"]


@pytest.mark.asyncio
async def test_openai_task_smoke_test_parses_control_generator() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.read().decode())
        assert body["text"]["format"]["type"] == "json_schema"
        assert body["text"]["format"]["name"] == "tutorguard_control_generator"
        input_text = body["input"][0]["content"]
        assert "json" in input_text.lower()
        return httpx.Response(
            200,
            json={
                "model": "gpt-test",
                "output_text": json.dumps(
                    {
                        "detected_question_type": "algebra",
                        "confidence": 0.93,
                        "detected_skills": ["linear equations"],
                        "likely_course_topics": ["solving equations"],
                        "reason": "The problem asks the student to solve a linear equation.",
                        "controls": [
                            {
                                "key": "explain_general_concept",
                                "label": "Explain general concept",
                                "description": "Allow concept-level explanation.",
                                "default_value": True,
                                "risk_level": "low",
                                "requires_help_level_at_least": 2,
                            },
                            {
                                "key": "show_first_algebraic_transformation",
                                "label": "Show first transformation",
                                "description": "Allow one algebraic transformation.",
                                "default_value": True,
                                "risk_level": "medium",
                                "requires_help_level_at_least": 4,
                            },
                            {
                                "key": "give_final_answer",
                                "label": "Allow final answer",
                                "description": "Allow final answer when policy permits.",
                                "default_value": False,
                                "risk_level": "high",
                                "requires_help_level_at_least": 4,
                            },
                        ],
                        "policy_warnings": [],
                    }
                ),
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAILLMProvider(api_key="sk-test", client=client)
    result = await run_llm_task_smoke_test(
        provider=provider,
        model="gpt-test",
        task=ModelTask.control_generator,
        prompt="Solve 2x + 4 = 12 for x.",
    )
    await client.aclose()

    assert result.ok is True
    assert result.provider == "openai"
    assert "detected_question_type" in result.parsed_fields
    assert "controls" in result.parsed_fields


@pytest.mark.asyncio
async def test_anthropic_provider_posts_to_messages_api() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://api.anthropic.com/v1/messages"
        assert request.headers["x-api-key"] == "anthropic-test"
        return httpx.Response(
            200,
            json={
                "model": "claude-test",
                "content": [{"type": "text", "text": '{"ok": true}'}],
                "usage": {"input_tokens": 1, "output_tokens": 2},
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    response = await AnthropicLLMProvider(api_key="anthropic-test", client=client).generate(
        _request("claude-test")
    )
    await client.aclose()

    assert response.text == '{"ok": true}'


@pytest.mark.asyncio
async def test_gemini_provider_posts_to_generate_content() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url).startswith(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-test:generateContent"
        )
        assert "key=gemini-test-key" in str(request.url)
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"text": '{"ok": true}'}]}}
                ],
                "usageMetadata": {"promptTokenCount": 1},
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    response = await GeminiLLMProvider(api_key="gemini-test-key", client=client).generate(
        _request("gemini-test")
    )
    await client.aclose()

    assert response.text == '{"ok": true}'


@pytest.mark.asyncio
async def test_xai_provider_posts_to_chat_completions() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://api.x.ai/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer xai-test"
        return httpx.Response(
            200,
            json={
                "model": "grok-test",
                "choices": [{"message": {"content": '{"ok": true}'}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 2},
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    response = await XAILLMProvider(api_key="xai-test", client=client).generate(
        _request("grok-test")
    )
    await client.aclose()

    assert response.text == '{"ok": true}'


def test_real_provider_requires_api_key() -> None:
    with pytest.raises(LLMProviderError) as exc_info:
        OpenAILLMProvider(api_key="")
    assert exc_info.value.code == LLMProviderErrorCode.MISSING_API_KEY


def _request(model: str) -> LLMRequest:
    return LLMRequest(
        system_prompt="System instruction",
        messages=[{"role": "user", "content": "Hello"}],
        model=model,
        response_format={"type": "json_object"},
        metadata={"task": "tutor_response"},
    )
