"""GET /api/documents/{id}/file and /thumbnail: the original uploaded PDF and its page-1 preview."""

from fastapi import APIRouter
from fastapi.responses import Response

from ...services import documents as service
from ..deps import DbDep, FilesDep
from ..responses import PDF_CONTENT, PNG_CONTENT, pdf_response, png_response

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/{document_id}/file", response_class=Response, responses=PDF_CONTENT)
def document_file(document_id: str, db: DbDep, files: FilesDep) -> Response:
    """The original PDF, shown in the browser."""
    data, filename = service.document_pdf(db, files, document_id)
    return pdf_response(data, filename, cache=True)


@router.get("/{document_id}/thumbnail", response_class=Response, responses=PNG_CONTENT)
def document_thumbnail(document_id: str, db: DbDep, files: FilesDep) -> Response:
    """Page 1 as a small PNG."""
    return png_response(service.document_thumbnail(db, files, document_id))
