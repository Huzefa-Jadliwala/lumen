"""GET /api/health: liveness probe."""

from fastapi import APIRouter

from ...schemas import HealthResponse

router = APIRouter(tags=["meta"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Health check for Docker and the Kubernetes readiness probe."""
    return HealthResponse()
