"""Domain errors and their mapping to HTTP responses.

Services and the pipeline raise these plain Python errors and never import FastAPI.
`register_exception_handlers` turns them into JSON responses in one place.
"""

import logging

import openai
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

log = logging.getLogger("lumen.errors")


class LumenError(Exception):
    """Base class. `status_code` is the HTTP status the API answers with."""

    status_code = 500


class NotFoundError(LumenError):
    """An id that does not exist (context, article, document) or a file that is not stored."""

    status_code = 404


class InvalidInputError(LumenError):
    """An upload or value the user sent cannot be used (not a PDF, not an image ...)."""

    status_code = 422


class PayloadTooLargeError(LumenError):
    """An upload above MAX_PDF_MB."""

    status_code = 413


class ProviderError(LumenError):
    """The model provider failed on one call (timeout, overload). Used where the caller can carry on without that
    one answer, e.g. one OCR page. Everywhere else provider errors stay LiteLLM's own errors, which subclass
    openai.APIError (handled below as 502)."""

    status_code = 502


class LLMNotConfiguredError(LumenError):
    """No API key is set, so no AI step can run."""

    status_code = 503


def _provider_message(exc: openai.APIError) -> str | None:
    """Pull the readable message out of the provider's error body (OpenAI and Gemini differ)."""
    body = getattr(exc, "body", None)
    if isinstance(body, dict):
        return body.get("message")
    if isinstance(body, list) and body and isinstance(body[0], dict):
        return body[0].get("error", {}).get("message")
    return None


def register_exception_handlers(app: FastAPI) -> None:
    """Answer every domain error and provider error as JSON `{"detail": ...}` with the right status code."""

    @app.exception_handler(LumenError)
    async def lumen_error(_: Request, exc: LumenError) -> JSONResponse:
        """Our own errors (404, 422, 413 ...) become JSON with their status code and message."""
        return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})

    @app.exception_handler(openai.APIError)
    async def provider_error(_: Request, exc: openai.APIError) -> JSONResponse:
        """Errors from the model provider (bad key, rate limit, overload) become a clear 502."""
        message = _provider_message(exc) or exc.__class__.__name__
        log.error("AI provider error: %s", message)
        return JSONResponse(status_code=ProviderError.status_code, content={"detail": f"AI provider error: {message}"})
