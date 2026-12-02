"""GET /api/documents/{id}/file and /thumbnail: the original uploaded PDF and its page-1 preview."""

from fastapi import APIRouter
from fastapi.responses import Response

from ...services import documents as service
from ..deps import DbDep, FilesDep
from ..responses import PDF_CONTENT, PNG_CONTENT, pdf_response, png_response

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/{document_id}/file", response_class=Response, responses=PDF_CONTENT)
def document_file(document_id: str, db: DbDep, files: FilesDep) -> Response:
    """The original uploaded PDF, shown next to the facts (step 2) and the evidence (step 4).

    The browser renders it with pdf.js and highlights the quote of the selected fact. Cached by the browser,
    because a stored file never changes. Error: 404 unknown document or no stored file.
    """
    data, filename = service.document_pdf(db, files, document_id)
    return pdf_response(data, filename, cache=True)


@router.get("/{document_id}/thumbnail", response_class=Response, responses=PNG_CONTENT)
def document_thumbnail(document_id: str, db: DbDep, files: FilesDep) -> Response:
    """Page 1 of the uploaded PDF as a small PNG, made with pypdfium2 at upload time.
    Shown on the saved pair cards. Error: 404 unknown document or no thumbnail."""
    return png_response(service.document_thumbnail(db, files, document_id))
