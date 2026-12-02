"""Contexts with their two documents and fact sheets (tables: contexts, documents, facts)."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ...schemas import Context, ContextSummary, DocumentSummary, Fact, FactSheet, Page, SourceDocument, document_summary
from ..models import ArticleModel, ContextModel, DocumentModel, FactModel


class ContextRepository:
    """Reads and writes contexts inside the caller's session (one per request)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, ctx: Context) -> None:
        """Save a context. A document that is already stored (reused from an earlier upload) is linked, not copied."""
        self.db.add(
            ContextModel(
                id=ctx.context_id,
                created_at=ctx.created_at,
                sender=self._document(ctx.sender, ctx.sender_facts, ctx.created_at),
                receiver=self._document(ctx.receiver, ctx.receiver_facts, ctx.created_at),
            )
        )
        self.db.flush()

    def _document(self, doc: SourceDocument, sheet: FactSheet, created_at: datetime) -> DocumentModel:
        """The existing row if this document was saved before (reused file), else a new one. So a reused PDF
        is stored once and shared by every pair that uses it."""
        return self.db.get(DocumentModel, doc.id) or _document_row(doc, sheet, created_at)

    def find_document(self, role: str, sha256: str) -> tuple[SourceDocument, FactSheet] | None:
        """The newest document read from exactly this file in this role, with its facts, if there is one."""
        row = self.db.scalars(
            select(DocumentModel)
            .where(DocumentModel.role == role, DocumentModel.sha256 == sha256)
            .options(selectinload(DocumentModel.facts))
            .order_by(DocumentModel.created_at.desc())
            .limit(1)
        ).first()
        return (_source_document(row), _fact_sheet(row)) if row else None

    def find_pair(self, sender_document_id: str, receiver_document_id: str) -> Context | None:
        """The newest context made of exactly these two documents, if there is one."""
        context_id = self.db.scalar(
            select(ContextModel.id)
            .where(
                ContextModel.sender_document_id == sender_document_id,
                ContextModel.receiver_document_id == receiver_document_id,
            )
            .order_by(ContextModel.created_at.desc())
            .limit(1)
        )
        return self.get(context_id) if context_id else None

    def get(self, context_id: str) -> Context | None:
        """One context with both documents and their facts, loaded in a few queries (no query per fact),
        or None if the id does not exist."""
        row = self.db.get(
            ContextModel,
            context_id,
            options=[
                selectinload(ContextModel.sender).selectinload(DocumentModel.facts),
                selectinload(ContextModel.receiver).selectinload(DocumentModel.facts),
            ],
        )
        if row is None:
            return None
        return Context(
            context_id=row.id,
            created_at=row.created_at,
            sender=_source_document(row.sender),
            receiver=_source_document(row.receiver),
            sender_facts=_fact_sheet(row.sender),
            receiver_facts=_fact_sheet(row.receiver),
        )

    def get_document(self, document_id: str) -> SourceDocument | None:
        """One document without its facts, e.g. to find its file."""
        row = self.db.get(DocumentModel, document_id)
        return _source_document(row) if row else None

    def count_articles(self, context_id: str) -> int:
        """How many articles were written from this context (shown on the pair cards)."""
        return self.db.scalar(select(func.count(ArticleModel.id)).where(ArticleModel.context_id == context_id)) or 0

    def list_summaries(self) -> list[ContextSummary]:
        """Newest first. Article and fact counts come from SQL, so the facts themselves are not loaded."""
        article_count = select(func.count(ArticleModel.id)).where(ArticleModel.context_id == ContextModel.id).scalar_subquery()
        rows = self.db.execute(
            select(ContextModel, article_count)
            .options(selectinload(ContextModel.sender), selectinload(ContextModel.receiver))
            .order_by(ContextModel.created_at.desc())
        ).all()
        fact_counts = dict(self.db.execute(select(FactModel.document_id, func.count()).group_by(FactModel.document_id)).all())
        return [
            ContextSummary(
                context_id=ctx.id,
                created_at=ctx.created_at,
                sender=_summary(ctx.sender, fact_counts.get(ctx.sender.id, 0)),
                receiver=_summary(ctx.receiver, fact_counts.get(ctx.receiver.id, 0)),
                articles=articles,
            )
            for ctx, articles in rows
        ]


def _document_row(doc: SourceDocument, sheet: FactSheet, created_at: datetime) -> DocumentModel:
    """A new documents row with its facts, from the pipeline's document and fact sheet."""
    return DocumentModel(
        id=doc.id,
        role=doc.role,
        filename=doc.filename,
        company_name=sheet.company_name,
        pages=[p.model_dump() for p in doc.pages],
        page_count=len(doc.pages),
        chunks=doc.chunks,
        ocr_pages=doc.ocr_pages,
        unreadable_pages=doc.unreadable_pages,
        file_key=doc.file_key,
        thumbnail_key=doc.thumbnail_key,
        sha256=doc.sha256,
        created_at=created_at,
        facts=[
            FactModel(label=f.id, position=i, statement=f.statement, quote=f.quote, page=f.page)
            for i, f in enumerate(sheet.facts)
        ],
    )


def _source_document(row: DocumentModel) -> SourceDocument:
    """A documents row back into the pipeline's SourceDocument (pages, chunks, stored file keys)."""
    return SourceDocument(
        id=row.id,
        role=row.role,
        filename=row.filename,
        pages=[Page.model_validate(p) for p in row.pages],
        chunks=row.chunks,
        unreadable_pages=row.unreadable_pages,
        file_key=row.file_key,
        thumbnail_key=row.thumbnail_key,
        sha256=row.sha256,
    )


def _fact_sheet(row: DocumentModel) -> FactSheet:
    """The facts rows of a document back into a FactSheet, keeping the S1/R1 labels the articles cite."""
    return FactSheet(
        company_name=row.company_name,
        facts=[Fact(id=f.label, statement=f.statement, quote=f.quote, page=f.page) for f in row.facts],
    )


def _summary(row: DocumentModel, facts: int) -> DocumentSummary:
    """The same summary the API builds from a full context, from a row and a fact count."""
    return document_summary(_source_document(row), row.company_name, facts)
