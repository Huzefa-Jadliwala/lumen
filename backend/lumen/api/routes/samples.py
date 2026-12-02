"""GET /api/samples/{role}: the sample sender or receiver PDF for the start screen."""

from fastapi import APIRouter
from fastapi.responses import Response

from ...schemas import Role
from ...services import samples as service
from ..responses import PDF_CONTENT, pdf_response

router = APIRouter(prefix="/samples", tags=["samples"])


@router.get("/{role}", response_class=Response, responses=PDF_CONTENT)
def sample_pdf(role: Role) -> Response:
    """The sample PDF; the browser puts it in the upload box like a dropped file."""
    data, filename = service.sample_pdf(role)
    return pdf_response(data, filename)
