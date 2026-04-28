"""Provider routes."""

from fastapi import APIRouter

from app.schemas.model_config import LLMProviderName, ModelTask
from app.services.llm.factory import SUPPORTED_LLM_PROVIDERS, get_llm_provider
from app.services.llm.http_utils import LLMProviderError
from app.services.llm.task_smoke_test import run_llm_task_smoke_test

router = APIRouter(prefix="/providers", tags=["providers"])


@router.get("")
def list_providers() -> dict[str, list[str]]:
    return {
        "llm_providers": list(SUPPORTED_LLM_PROVIDERS),
        "tasks": [task.value for task in ModelTask],
    }


@router.post("/test-llm")
async def test_llm_provider(
    provider: LLMProviderName = LLMProviderName.mock,
    model: str = "mock-tutor",
    task: ModelTask = ModelTask.tutor_response,
    prompt: str = "I am stuck solving 2x + 4 = 12. What should I try first?",
) -> dict[str, object]:
    llm_provider = get_llm_provider(provider.value)
    try:
        result = await run_llm_task_smoke_test(
            provider=llm_provider,
            model=model,
            task=task,
            prompt=prompt,
        )
    except (LLMProviderError, NotImplementedError, ValueError) as exc:
        return {
            "ok": False,
            "provider": provider.value,
            "model": model,
            "task": task.value,
            "message": str(exc),
            "error_code": exc.code.value if isinstance(exc, LLMProviderError) else None,
        }

    return result.model_dump(mode="json")
