"""Create and read contexts (two PDFs -> two fact sheets).

Reading one PDF:
1. Text layer per page (pypdf). Validation happens here, before any model call.
2. Pages without text (scans) -> page image -> the model transcribes it (OCR).
3. Short document -> one fact-extraction call; long document -> one call per chunk, then merge.
4. Code drops every fact whose quote is not in the text.
Then: the original PDFs and page-1 thumbnails go to the file store, and the first article ideas are suggested.

A file that was read before (same bytes = same SHA-256, same role) is not read again: its saved text and facts are
reused, so the same PDF always gives the same facts and costs no tokens. If both PDFs were read before as a pair, that
saved pair is returned as it is (no model call at all).
"""

import hashlib
import logging
from dataclasses import dataclass

from sqlalchemy.orm import Session

from ..config import settings
from ..core.errors import InvalidInputError, LumenError, NotFoundError
from ..core.ids import new_id
from ..db.repositories import ContextRepository, IdeaRepository
from ..documents import extract_pages, has_text, render_page_png, render_thumbnail_png, split_into_chunks
from ..files import FileStore
from ..llm import LLM, track_usage
from ..pipeline import build_fact_sheet, suggest_ideas, transcribe_pages
from ..schemas import (
    Context,
    ContextDetail,
    ContextResponse,
    ContextSummary,
    FactSheet,
    IdeaDraft,
    Page,
    Role,
    SourceDocument,
)

log = logging.getLogger("lumen.services")


# Where a document's files go in the file store: documents/doc_ab12.pdf and documents/doc_ab12.png.
_FILE_FOLDER = "documents"


@dataclass(frozen=True)
class PdfUpload:
    """One uploaded file, as the route received it."""

    filename: str
    data: bytes


def create_context(llm: LLM, db: Session, files: FileStore, sender: PdfUpload, receiver: PdfUpload) -> ContextResponse:
    """Read both PDFs into fact sheets (or reuse them if read before), keep the files, suggest the first ideas and
    save it all as one context."""
    # Read both PDFs first, so a bad file fails fast and costs no tokens.
    sender_doc = _read_pdf("sender", sender)
    receiver_doc = _read_pdf("receiver", receiver)
    repo = ContextRepository(db)

    with track_usage() as usage:
        sender_doc, sender_facts = _read_or_reuse(llm, repo, files, sender_doc, sender.data)
        receiver_doc, receiver_facts = _read_or_reuse(llm, repo, files, receiver_doc, receiver.data)
        # Both files known and already saved as this pair: open that pair instead of making a copy.
        if saved := repo.find_pair(sender_doc.id, receiver_doc.id):
            log.info("context=%s reused: the same two PDFs were read before", saved.context_id)
            summary = ContextSummary.of(saved, repo.count_articles(saved.context_id))
            return ContextResponse(**summary.model_dump(), usage=usage)
        ctx = Context(
            context_id=new_id("ctx"),
            sender=sender_doc,
            receiver=receiver_doc,
            sender_facts=sender_facts,
            receiver_facts=receiver_facts,
        )
        ideas = _first_ideas(llm, ctx)

    repo.add(ctx)
    IdeaRepository(db).add(ctx.context_id, ideas)
    return ContextResponse(**ContextSummary.of(ctx).model_dump(), usage=usage)


def list_contexts(db: Session) -> list[ContextSummary]:
    """Saved document pairs, newest first, so a new article can reuse them without another upload."""
    return ContextRepository(db).list_summaries()


def get_context(db: Session, context_id: str) -> Context:
    """The saved context, or NotFoundError."""
    ctx = ContextRepository(db).get(context_id)
    if ctx is None:
        raise NotFoundError("Unknown context_id")
    return ctx


def get_context_detail(db: Session, context_id: str) -> ContextDetail:
    """Everything the workspace screen shows: both documents, their facts and the article ideas."""
    ctx = get_context(db, context_id)
    summary = ContextSummary.of(ctx, articles=ContextRepository(db).count_articles(context_id))
    return ContextDetail(
        **summary.model_dump(),
        sender_facts=ctx.sender_facts,
        receiver_facts=ctx.receiver_facts,
        ideas=IdeaRepository(db).list(context_id),
    )


def _read_pdf(role: Role, upload: PdfUpload) -> SourceDocument:
    """The text layer of every page, validated before any model call (a bad file costs no tokens)."""
    try:
        pages = extract_pages(upload.data)
    except LumenError as exc:
        raise type(exc)(f"{role} PDF: {exc}") from exc  # same status code, clearer message

    # Checked here, before any model call: a scan without OCR, or more scanned pages than OCR may read.
    scanned = sum(not has_text(p) for p in pages)
    if scanned == len(pages) and not settings.ocr_enabled:
        raise InvalidInputError(f"{role} PDF: no text found. It looks scanned, and OCR is switched off (OCR_ENABLED).")
    if settings.ocr_enabled and scanned > settings.max_ocr_pages:
        raise InvalidInputError(
            f"{role} PDF: {scanned} pages have no text layer; OCR reads at most {settings.max_ocr_pages} pages per PDF."
        )
    return SourceDocument(role=role, filename=upload.filename or f"{role}.pdf", pages=pages)


def _read_or_reuse(
    llm: LLM, repo: ContextRepository, files: FileStore, doc: SourceDocument, data: bytes
) -> tuple[SourceDocument, FactSheet]:
    """The document and its facts: the saved ones if this exact file was read before in this role, else read now
    (OCR, facts) and keep the file."""
    fingerprint = hashlib.sha256(data).hexdigest()
    if saved := repo.find_document(doc.role, fingerprint):
        log.info("role=%s reused document=%s: this file was read before", doc.role, saved[0].id)
        return saved
    doc = _ocr_scanned_pages(llm, doc.model_copy(update={"sha256": fingerprint}), data)
    doc, facts = _extract_facts(llm, doc)
    return _store_files(files, doc, data), facts


def _ocr_scanned_pages(llm: LLM, doc: SourceDocument, data: bytes) -> SourceDocument:
    """Replace pages without a text layer by the model's transcription of the page image (or drop them if OCR is off)."""
    scanned = [p.number for p in doc.pages if not has_text(p)]
    texts: dict[int, str] = {}
    if scanned and settings.ocr_enabled:
        texts = transcribe_pages(llm, doc.role, {n: render_page_png(data, n) for n in scanned})

    pages = [p if has_text(p) else Page(number=p.number, text=texts.get(p.number, ""), ocr=True) for p in doc.pages]
    readable = [p for p in pages if p.text.strip()]
    if not readable:
        raise InvalidInputError(f"{doc.role} PDF: no text found, not even with OCR.")
    # Reported, never hidden: the user sees which pages are missing from the facts.
    unreadable = [p.number for p in pages if not p.text.strip()]
    return doc.model_copy(update={"pages": readable, "unreadable_pages": unreadable})


def _extract_facts(llm: LLM, doc: SourceDocument) -> tuple[SourceDocument, FactSheet]:
    """Short documents are read in one call, long ones in chunks; the document remembers how many."""
    chunks = split_into_chunks(doc.pages)
    sheet = build_fact_sheet(llm, doc.role, chunks)
    return doc.model_copy(update={"chunks": len(chunks)}), sheet


def _store_files(files: FileStore, doc: SourceDocument, data: bytes) -> SourceDocument:
    """Keep the original PDF (to open it later) and a page-1 thumbnail (for the preview card)."""
    file_key = f"{_FILE_FOLDER}/{doc.id}.pdf"
    files.save(file_key, data)
    thumbnail_key: str | None = f"{_FILE_FOLDER}/{doc.id}.png"
    try:
        files.save(thumbnail_key, render_thumbnail_png(data))
    except Exception:  # a preview is optional; the document is still usable without one
        log.warning("thumbnail failed for %s", doc.id, exc_info=True)
        thumbnail_key = None
    return doc.model_copy(update={"file_key": file_key, "thumbnail_key": thumbnail_key})


def _first_ideas(llm: LLM, ctx: Context) -> list[IdeaDraft]:
    """Ideas are a convenience: if this one call fails, the facts (the expensive part) are still saved and the UI
    offers "Get ideas" instead of losing the whole upload."""
    try:
        return suggest_ideas(llm, ctx, settings.ideas_per_request, existing=[])
    except Exception:  # see docstring
        log.warning("first ideas failed for %s", ctx.context_id, exc_info=True)
        return []
