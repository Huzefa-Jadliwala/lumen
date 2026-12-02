"""File responses (PDFs, PNGs) shared by the routes: headers and OpenAPI docs in one place."""

from typing import Any

from fastapi.responses import Response

# OpenAPI docs for routes that answer with a file instead of JSON.
PDF_CONTENT: dict[int | str, dict[str, Any]] = {200: {"content": {"application/pdf": {}}}}
PNG_CONTENT: dict[int | str, dict[str, Any]] = {200: {"content": {"image/png": {}}}}

# A stored document never changes, so the browser may keep it for a day (page jumps reuse the same file).
IMMUTABLE_FILE_CACHE = "private, max-age=86400"


def pdf_response(data: bytes, filename: str, *, cache: bool = False) -> Response:
    """A PDF the browser shows inline; `filename` is the name it gets when saved."""
    safe_name = filename.replace('"', "")  # a quote would end the header value early
    headers = {"Content-Disposition": f'inline; filename="{safe_name}"'}
    if cache:
        headers["Cache-Control"] = IMMUTABLE_FILE_CACHE
    return Response(content=data, media_type="application/pdf", headers=headers)


def png_response(data: bytes) -> Response:
    """A stored PNG (a page-1 thumbnail), cached like the document it belongs to."""
    return Response(content=data, media_type="image/png", headers={"Cache-Control": IMMUTABLE_FILE_CACHE})
