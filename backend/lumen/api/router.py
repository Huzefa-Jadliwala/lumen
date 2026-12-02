"""All routes, mounted under /api so the frontend proxy needs a single rule."""

from fastapi import APIRouter

from .routes import articles, contexts, documents, health, samples

API_PREFIX = "/api"

api_router = APIRouter(prefix=API_PREFIX)
for module in (health, contexts, documents, samples, articles):
    api_router.include_router(module.router)
