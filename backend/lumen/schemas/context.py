"""A context = one sender PDF + one receiver PDF and their fact sheets."""

from datetime import UTC, datetime

from pydantic import BaseModel, Field

from .idea import ArticleIdea
from .source import FactSheet, SourceDocument
from .usage import TokenTotals


class Context(BaseModel):
    """Stored server-side. The raw pages stay here; the API only returns summaries and facts."""

    context_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    sender: SourceDocument
    receiver: SourceDocument
    sender_facts: FactSheet
    receiver_facts: FactSheet

    @property
    def fact_ids(self) -> set[str]:
        """Every fact id of both fact sheets: the only ids an idea or a fact check may cite."""
        return {f.id for f in self.sender_facts.facts + self.receiver_facts.facts}


class DocumentSummary(BaseModel):
    """One document in a list: how it was read and how many facts it gave, without the facts themselves."""

    document_id: str
    has_file: bool = Field(False, description="The original PDF is stored: GET /documents/{id}/file and /thumbnail work")
    company: str
    filename: str
    pages: int
    facts: int
    chunks: int = Field(1, description="How many pieces the text was split into for fact extraction (1 = read in one go)")
    ocr_pages: int = Field(0, description="Pages without a text layer that were read by OCR")
    ocr_page_numbers: list[int] = Field(
        default_factory=list, description="Which pages were read by OCR; facts from them deserve a second look"
    )
    unreadable_pages: list[int] = Field(
        default_factory=list, description="Pages where no text could be read, not even by OCR; facts from them are missing"
    )


def document_summary(doc: SourceDocument, company: str, facts: int) -> DocumentSummary:
    """The summary of one document. Takes the fact count, so lists can count facts in SQL instead of loading them."""
    return DocumentSummary(
        document_id=doc.id,
        has_file=doc.file_key is not None,
        company=company,
        filename=doc.filename,
        pages=len(doc.pages),
        facts=facts,
        chunks=doc.chunks,
        ocr_pages=doc.ocr_pages,
        ocr_page_numbers=[p.number for p in doc.pages if p.ocr],
        unreadable_pages=doc.unreadable_pages,
    )


class ContextSummary(BaseModel):
    """One saved pair of documents, e.g. in GET /contexts. New articles can be written from it without uploading again."""

    context_id: str
    created_at: datetime
    sender: DocumentSummary
    receiver: DocumentSummary
    articles: int = Field(0, description="Articles written from this context so far")

    @classmethod
    def of(cls, ctx: Context, articles: int = 0) -> "ContextSummary":
        """The short version for the pair cards."""
        return cls(
            context_id=ctx.context_id,
            created_at=ctx.created_at,
            sender=document_summary(ctx.sender, ctx.sender_facts.company_name, len(ctx.sender_facts.facts)),
            receiver=document_summary(ctx.receiver, ctx.receiver_facts.company_name, len(ctx.receiver_facts.facts)),
            articles=articles,
        )


class ContextResponse(ContextSummary):
    """Answer of POST /contexts: the summary plus the tokens reading the PDFs used."""

    usage: TokenTotals


class ContextDetail(ContextSummary):
    """Answer of GET /contexts/{id}: everything the workspace screen shows. The facts the writer may use (for human
    review) and the suggested article ideas."""

    sender_facts: FactSheet
    receiver_facts: FactSheet
    ideas: list[ArticleIdea]
