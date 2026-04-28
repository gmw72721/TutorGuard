"""Model configuration storage helpers."""

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import ModelConfig
from app.schemas.model_config import ModelConfigUpdate, ReasoningPolicy


def get_active_model_config(db: Session, settings: Settings) -> ModelConfig:
    config = db.scalars(select(ModelConfig).where(ModelConfig.active.is_(True))).first()
    if config is not None:
        return config

    config = ModelConfig(
        active=True,
        tutor_response_provider=settings.llm_provider,
        tutor_response_model="mock-tutor"
        if settings.llm_provider == "mock"
        else _default_model_for_provider(settings.llm_provider, settings),
        control_generator_provider=settings.llm_provider,
        control_generator_model="mock-control-generator"
        if settings.llm_provider == "mock"
        else _default_model_for_provider(settings.llm_provider, settings),
        reasoning_policy=ReasoningPolicy().model_dump(mode="json"),
    )
    db.add(config)
    db.commit()
    db.refresh(config)
    return config


def update_active_model_config(
    db: Session, settings: Settings, payload: ModelConfigUpdate
) -> ModelConfig:
    db.execute(update(ModelConfig).where(ModelConfig.active.is_(True)).values(active=False))
    config = ModelConfig(active=True, **payload.model_dump(mode="json"))
    db.add(config)
    db.commit()
    db.refresh(config)
    return config


def _default_model_for_provider(provider: str, settings: Settings) -> str:
    return {
        "openai": settings.openai_default_model,
        "anthropic": settings.anthropic_default_model,
        "gemini": settings.gemini_default_model,
        "xai": settings.xai_default_model,
    }.get(provider, "mock-tutor")
