"""Health routes."""

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class HealthRead(BaseModel):
    """Stable health-check shape used by frontend API connectivity checks."""

    status: str


@router.get("/health", response_model=HealthRead)
async def health() -> HealthRead:
    return HealthRead(status="ok")
