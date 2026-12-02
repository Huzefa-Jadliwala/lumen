"""Answer of GET /api/health."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """The API is up. Docker (and later Kubernetes, as readiness probe) asks this every few seconds."""

    status: Literal["ok"] = "ok"
