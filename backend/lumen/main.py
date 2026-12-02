"""FastAPI application (API only). The React UI in ../frontend calls these endpoints.

Run:  uvicorn lumen.main:app --reload   (from the backend/ folder)
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from . import __version__
from .api import api_router
from .api.router import API_PREFIX
from .config import settings, setup_logging
from .core.errors import register_exception_handlers
from .db.migrate import upgrade_to_latest


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Startup: bring the database to the latest migration before the first request."""
    upgrade_to_latest(settings.database_url)
    yield


def create_app() -> FastAPI:
    """Build the FastAPI app: logging, Swagger at /api/docs, error handlers and all routes under /api.
    The lifespan runs the database migrations at startup."""
    setup_logging(settings.log_level)
    app = FastAPI(
        lifespan=lifespan,
        title="Lumen API",
        description="Turns two company PDFs into a fact-checked B2B newsletter article.",
        version=__version__,
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=f"{API_PREFIX}/redoc",
        openapi_url=f"{API_PREFIX}/openapi.json",
    )

    # The UI reaches the API through a proxy (Vite in dev, nginx in Docker), so CORS is only
    # needed when the frontend is hosted on another domain.
    if settings.cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"])

    register_exception_handlers(app)
    app.include_router(api_router)

    @app.get("/", include_in_schema=False)
    def index() -> RedirectResponse:
        """Opening the API's root URL leads to Swagger."""
        return RedirectResponse(f"{API_PREFIX}/docs")

    return app


app = create_app()
