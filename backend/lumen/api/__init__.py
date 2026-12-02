"""HTTP layer: routes, request parsing and dependencies. No business logic lives here."""

from .router import api_router

__all__ = ["api_router"]
