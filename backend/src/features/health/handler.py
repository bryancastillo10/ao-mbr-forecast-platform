"""Process liveness; this does not claim database or worker readiness."""

from fastapi import APIRouter

from src.features.health.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["health"])
def health() -> HealthResponse:
    return HealthResponse()
