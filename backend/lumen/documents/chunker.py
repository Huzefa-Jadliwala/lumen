"""Split a long document into chunks for fact extraction.

Why split even though we do not search: one model call can only return so many facts (the answer has a length
limit), and long inputs make models skip facts in the middle. So a long PDF is read in pieces, the facts of all
pieces are merged afterwards (pipeline/merge.py). A short PDF stays one chunk, so nothing changes for it.

Rules:
- Split on page boundaries, so every fact keeps its exact page number and quote.
- Neighbouring chunks share `overlap_pages` page(s), so a fact that runs over a page break is still seen whole.
  The duplicates this creates are removed by the merge step.
- A single page that is bigger than the limit becomes a chunk on its own (pages are never cut).
"""

from ..config import settings
from ..schemas import Chunk, Page, pages_text

# A common rule of thumb for English text: about 4 characters per token. Good enough to size chunks;
# the real count comes back from the model with every call.
CHARS_PER_TOKEN = 4


def estimate_tokens(text: str) -> int:
    """A rough token count, rounded up."""
    return len(text) // CHARS_PER_TOKEN + 1


def split_into_chunks(pages: list[Page], max_tokens: int | None = None, overlap_pages: int | None = None) -> list[Chunk]:
    """One chunk when the whole document fits in `max_tokens`, else page-aligned chunks with overlap."""
    max_tokens = settings.chunk_max_tokens if max_tokens is None else max_tokens
    overlap = settings.chunk_overlap_pages if overlap_pages is None else overlap_pages
    if not pages:
        return []
    if estimate_tokens(pages_text(pages)) <= max_tokens:
        return [Chunk(pages=pages)]

    sizes = [estimate_tokens(pages_text([p])) for p in pages]
    chunks: list[Chunk] = []
    start = 0
    while start < len(pages):
        end, used = start, 0
        # Add pages while they fit; a chunk always gets at least one page.
        while end < len(pages) and (end == start or used + sizes[end] <= max_tokens):
            used += sizes[end]
            end += 1
        chunks.append(Chunk(pages=pages[start:end]))
        if end == len(pages):
            break
        # Step back `overlap` pages for the next chunk, but always move forward by at least one page.
        start = max(end - overlap, start + 1)
    return chunks
