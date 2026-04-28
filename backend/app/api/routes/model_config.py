"""Model configuration routes."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.model_config import (
    LLMProviderName,
    ModelConfigRead,
    ModelConfigTestTaskRequest,
    ModelConfigTestTaskResponse,
    ModelConfigUpdate,
    ModelTask,
)
from app.services.llm.factory import get_llm_provider
from app.services.llm.http_utils import LLMProviderError
from app.services.llm.task_smoke_test import run_llm_task_smoke_test
from app.services.model_config import get_active_model_config, update_active_model_config

router = APIRouter(prefix="/model-config", tags=["model-config"])
DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]


@router.get("", response_model=ModelConfigRead)
def read_model_config(db: DbSession, settings: AppSettings) -> ModelConfigRead:
    return get_active_model_config(db, settings)


@router.put("", response_model=ModelConfigRead)
def put_model_config(
    payload: ModelConfigUpdate,
    db: DbSession,
    settings: AppSettings,
) -> ModelConfigRead:
    return update_active_model_config(db, settings, payload)


@router.post("/test-task", response_model=ModelConfigTestTaskResponse)
async def test_model_config_task(
    payload: ModelConfigTestTaskRequest,
    db: DbSession,
    settings: AppSettings,
) -> ModelConfigTestTaskResponse:
    config = get_active_model_config(db, settings)
    if payload.task == ModelTask.tutor_response:
        provider_name = config.tutor_response_provider
        model = config.tutor_response_model
    else:
        provider_name = config.control_generator_provider
        model = config.control_generator_model

    provider = get_llm_provider(provider_name)
    try:
        result = await run_llm_task_smoke_test(
            provider=provider,
            model=model,
            task=payload.task,
            prompt=payload.prompt,
        )
    except (LLMProviderError, NotImplementedError, ValueError) as exc:
        return ModelConfigTestTaskResponse(
            task=payload.task,
            provider=provider_name,
            model=model,
            ok=False,
            message=str(exc),
            error_code=exc.code.value if isinstance(exc, LLMProviderError) else None,
        )

    return ModelConfigTestTaskResponse(
        task=payload.task,
        provider=LLMProviderName(result.provider),
        model=result.model,
        ok=result.ok,
        message=result.message,
        parsed_response=result.parsed_response,
        parsed_fields=result.parsed_fields,
    )
