"""LLM provider interface."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class LLMRequest:
    system_prompt: str
    messages: list[dict[str, str]]
    model: str
    temperature: float = 0.0
    max_output_tokens: int = 800
    max_tokens: int | None = None
    reasoning_effort: str = "none"
    response_format: dict[str, Any] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    file_search_enabled: bool = False
    vector_store_ids: list[str] = field(default_factory=list)
    file_search_max_results: int = 3
    include_file_search_results: bool = True

    @property
    def output_token_limit(self) -> int:
        return self.max_tokens if self.max_tokens is not None else self.max_output_tokens


@dataclass(frozen=True)
class LLMResponse:
    text: str
    provider: str
    model: str
    raw_response: dict[str, Any] | None = None
    usage: dict[str, Any] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class LLMProvider(Protocol):
    provider_name: str

    async def generate(self, request: LLMRequest) -> LLMResponse:
        """Generate a response for a structured provider request."""
