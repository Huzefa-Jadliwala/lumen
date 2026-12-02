"""GET /api/samples/{role}: the sample sender or receiver PDF for the start screen."""

from fastapi import APIRouter
from fastapi.responses import Response

from ...schemas import Role
from ...services import samples as service
from ..responses import PDF_CONTENT, pdf_response

router = APIRouter(prefix="/samples", tags=["samples"])


@router.get("/{role}", response_class=Response, responses=PDF_CONTENT)
def sample_pdf(role: Role) -> Response:
    """Step 1, "Try with sample PDFs": the sample sender or receiver PDF (`role` = sender or receiver).

    The browser puts it in the upload box as if the user dropped the file, so the normal upload runs.
    The files come from SAMPLE_SENDER_PDF / SAMPLE_RECEIVER_PDF. Error: 404 no sample configured.
    """
    data, filename = service.sample_pdf(role)
    return pdf_response(data, filename)
