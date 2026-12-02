"""Source material: the uploaded PDFs and the facts extracted from them."""

from typing import Literal

from pydantic import BaseModel, Field

from ..core.ids import new_id

Role = Literal["sender", "receiver"]

# Fact ids start with the role's letter: S1, S2 ... for the sender, R1, R2 ... for the receiver.
FACT_ID_PREFIX: dict[Role, str] = {"sender": "S", "receiver": "R"}


class Page(BaseModel):
    """The cleaned text of one PDF page."""

    number: int
    text: str
    ocr: bool = Field(False, description="True when the page had no text layer and was read from its image")


def pages_text(pages: list[Page]) -> str:
    """The text the model reads: every page with a "[page N]" marker, so it can cite page numbers."""
    return "\n\n".join(f"[page {p.number}]\n{p.text}" for p in pages)


class Chunk(BaseModel):
    """A run of whole pages that one fact-extraction call reads (see documents/chunker.py)."""

    pages: list[Page]

    @property
    def text(self) -> str:
        """All pages as one text, with page markers."""
        return pages_text(self.pages)

    @property
    def first_page(self) -> int:
        """Number of the first page in this document or chunk."""
        return self.pages[0].number

    @property
    def last_page(self) -> int:
        """Number of the last page in this document or chunk."""
        return self.pages[-1].number


class SourceDocument(BaseModel):
    """One uploaded PDF as the pipeline sees it: its pages and how they were read."""

    id: str = Field(default_factory=lambda: new_id("doc"))
    role: Role
    filename: str
    pages: list[Page]
    chunks: int = 1  # how many pieces fact extraction used; set by the context service
    # Pages where no text could be read, not even with OCR (blank, or the model failed on them). Their facts are missing.
    unreadable_pages: list[int] = Field(default_factory=list)
    # Where the original PDF and its page-1 thumbnail are kept (files/). None for documents saved before files were kept.
    file_key: str | None = None
    thumbnail_key: str | None = None
    # SHA-256 of the PDF's bytes: the same file uploaded again in the same role reuses this document and its facts.
    # None for documents saved before fingerprints were kept.
    sha256: str | None = None

    @property
    def ocr_pages(self) -> int:
        """How many pages were read by OCR."""
        return sum(p.ocr for p in self.pages)


class Fact(BaseModel):
    """One atomic, checkable statement taken from a source PDF."""

    id: str = Field(description="S1, S2 ... for the sender, R1, R2 ... for the receiver")
    statement: str = Field(description="The fact in one short sentence")
    quote: str = Field(description="Exact supporting text copied from the PDF")
    page: int


class FactSheet(BaseModel):  # all facts of one PDF (comment, not docstring: see schemas/article.py)
    company_name: str
    facts: list[Fact]
