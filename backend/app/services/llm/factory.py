"""LLM provider factory."""

from app.services.llm.anthropic_provider import AnthropicLLMProvider
from app.services.llm.base import LLMProvider
from app.services.llm.gemini_provider import GeminiLLMProvider
from app.services.llm.mock import MockLLMProvider
from app.services.llm.openai_provider import OpenAILLMProvider
from app.services.llm.xai_provider import XAILLMProvider

SUPPORTED_LLM_PROVIDERS = ("mock", "openai", "anthropic", "gemini", "xai")


def get_llm_provider(provider_name: str) -> LLMProvider:
    normalized = provider_name.lower()
    if normalized == "mock":
        return MockLLMProvider()
    if normalized == "openai":
        return OpenAILLMProvider()
    if normalized == "anthropic":
        return AnthropicLLMProvider()
    if normalized == "gemini":
        return GeminiLLMProvider()
    if normalized == "xai":
        return XAILLMProvider()
    raise ValueError(f"Unsupported LLM provider: {provider_name}")
