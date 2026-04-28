"""FastAPI application entrypoint."""

import logging
import time

from fastapi import FastAPI
from starlette.requests import Request

from app.api.routes.analytics import router as analytics_router
from app.api.routes.assignments import router as assignments_router
from app.api.routes.courses import router as courses_router
from app.api.routes.health import router as health_router
from app.api.routes.interactions import router as interactions_router
from app.api.routes.materials import router as materials_router
from app.api.routes.model_config import router as model_config_router
from app.api.routes.providers import router as providers_router
from app.api.routes.questions import router as questions_router
from app.api.routes.tutor import router as tutor_router
from app.core.config import get_settings
from app.core.cors import configure_cors
from app.core.logging import configure_logging

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "Backend-only professor/admin MVP for configuring AI homework tutoring behavior."
        ),
    )
    configure_cors(app, settings)

    @app.middleware("http")
    async def log_request_duration(request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = int((time.perf_counter() - started) * 1000)
        logger.debug(
            "request_completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response

    app.include_router(health_router, prefix="/api")
    app.include_router(health_router, prefix=settings.api_v1_prefix)
    app.include_router(courses_router, prefix=settings.api_v1_prefix)
    app.include_router(assignments_router, prefix=settings.api_v1_prefix)
    app.include_router(model_config_router, prefix=settings.api_v1_prefix)
    app.include_router(materials_router, prefix=settings.api_v1_prefix)
    app.include_router(providers_router, prefix=settings.api_v1_prefix)
    app.include_router(questions_router, prefix=settings.api_v1_prefix)
    app.include_router(tutor_router, prefix=settings.api_v1_prefix)
    app.include_router(interactions_router, prefix=settings.api_v1_prefix)
    app.include_router(analytics_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
