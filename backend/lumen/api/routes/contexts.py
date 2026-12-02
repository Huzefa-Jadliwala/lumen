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
    """Read both PDFs, extract a fact sheet per company, keep the files and suggest article ideas.
    Returns a `context_id` for POST /articles (any number of articles)."""
    sender = service.PdfUpload(filename=sender_pdf.filename or "", data=await sender_pdf.read())
    receiver = service.PdfUpload(filename=receiver_pdf.filename or "", data=await receiver_pdf.read())
    # The LLM calls block; run them in a worker thread so the event loop keeps serving other requests.
    return await run_in_threadpool(service.create_context, llm, db, files, sender, receiver)


@router.get("", response_model=list[ContextSummary])
def list_contexts(db: DbDep) -> list[ContextSummary]:
    """Saved document pairs, newest first, with how many articles each has. Pick one to write another article."""
    return service.list_contexts(db)


@router.get("/{context_id}", response_model=ContextDetail)
def get_context(context_id: str, db: DbDep) -> ContextDetail:
    """Both documents, their fact sheets (for human review: what the writer may use) and the article ideas."""
    return service.get_context_detail(db, context_id)


@router.post("/{context_id}/ideas", response_model=IdeasResponse)
def more_ideas(context_id: str, llm: LLMDep, db: DbDep) -> IdeasResponse:
    """Suggest more article angles (one model call). Each idea cites the facts that support it."""
    return ideas_service.more_ideas(llm, db, context_id)
