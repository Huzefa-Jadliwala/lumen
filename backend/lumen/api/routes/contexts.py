"""POST /api/contexts: two PDFs in, fact sheets + article ideas out. GET: the saved pairs and one pair in detail.
POST /api/contexts/{id}/ideas: more article ideas."""

from typing import Annotated

from fastapi import APIRouter, File, UploadFile
from fastapi.concurrency import run_in_threadpool

from ...schemas import ContextDetail, ContextResponse, ContextSummary, IdeasResponse
from ...services import contexts as service
from ...services import ideas as ideas_service
from ..deps import DbDep, FilesDep, LLMDep

router = APIRouter(prefix="/contexts", tags=["contexts"])


@router.post("", response_model=ContextResponse, status_code=201)
async def create_context(
    llm: LLMDep,
    db: DbDep,
    files: FilesDep,
    sender_pdf: Annotated[UploadFile, File(description="PDF about the company that sends the newsletter")],
    receiver_pdf: Annotated[UploadFile, File(description="PDF about the company that receives it")],
) -> ContextResponse:
    """Step 1 → 2 (Upload PDFs): read both PDFs and save them as one pair, called a "context".

    What happens, per PDF:
    - check the file (is it a PDF, not too big) before any AI call, so a bad file costs no tokens;
    - same file uploaded before in the same role (same SHA-256)? reuse its saved text and facts: 0 AI calls;
    - otherwise: read the text per page, OCR pages without a text layer, extract facts with exact quotes
      (long PDFs in chunks), drop facts whose quote is not in the PDF, store the original PDF and a thumbnail.

    Then one AI call suggests 4 article ideas (if it fails, the facts are still saved).
    The same pair uploaded again returns the saved context at once.

    Returns the `context_id`, used by POST /articles for any number of articles.
    Errors: 413 file too large · 422 not a PDF or no readable text · 502 AI provider failed · 503 no API key set.
    """
    sender = service.PdfUpload(filename=sender_pdf.filename or "", data=await sender_pdf.read())
    receiver = service.PdfUpload(filename=receiver_pdf.filename or "", data=await receiver_pdf.read())
    # The LLM calls block; run them in a worker thread so the event loop keeps serving other requests.
    return await run_in_threadpool(service.create_context, llm, db, files, sender, receiver)


@router.get("", response_model=list[ContextSummary])
def list_contexts(db: DbDep) -> list[ContextSummary]:
    """Start screen ("Your pairs" cards and "Show all"): every saved PDF pair, newest first.

    Each item has both documents (company, filename, number of facts) and how many articles were written from it,
    so the editor can continue with a pair without uploading again. No AI calls.
    """
    return service.list_contexts(db)


@router.get("/{context_id}", response_model=ContextDetail)
def get_context(context_id: str, db: DbDep) -> ContextDetail:
    """Steps 2 and 3 (Review facts, Pick an idea): everything about one saved pair.

    Returns both documents (filename, pages, unreadable pages), their fact sheets with quote and page per fact
    (the only facts the writer may use, so the editor reviews them here) and the article ideas so far.
    No AI calls. Error: 404 unknown context_id.
    """
    return service.get_context_detail(db, context_id)


@router.post("/{context_id}/ideas", response_model=IdeasResponse)
def more_ideas(context_id: str, llm: LLMDep, db: DbDep) -> IdeasResponse:
    """Step 3, "More ideas" button: suggest new article angles for a saved pair.

    One AI call. New ideas never repeat an earlier title, and code keeps only ideas whose cited fact ids exist
    (at least one sender and one receiver fact). Returns all ideas of the pair, old and new.
    Errors: 404 unknown context_id · 502 AI provider failed.
    """
    return ideas_service.more_ideas(llm, db, context_id)
