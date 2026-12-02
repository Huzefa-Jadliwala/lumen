"""GET /api/health: liveness probe."""

from fastapi import APIRouter

from ...schemas import HealthResponse

router = APIRouter(tags=["meta"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Is the API up? Always answers {"status": "ok"}, without touching the database or the AI model.
    Used by Docker Compose (the web container waits for it) and the deploy script; in Kubernetes it would be
    the readiness probe."""
    return HealthResponse()
