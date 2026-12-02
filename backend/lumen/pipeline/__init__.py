"""The GenAI pipeline. Pure logic: it gets an `LLM` and data, and knows nothing about HTTP or storage.

facts.py    PDF text -> fact sheet per company (each fact has an exact quote + page); long PDFs per chunk
merge.py    chunk fact sheets -> one fact sheet without duplicates
ideas.py    fact sheets -> suggested article angles (cited fact ids checked in code)
ocr.py      scanned page images -> text, so the quote check also works for scans
parallel.py run model calls at the same time (chunks, OCR pages)
selection.py long fact lists: pick the facts that fit the editor's angle before writing (one call)
writer.py   fact sheets + prompt -> draft with citations -> rule check -> fact check -> repair loop
claims.py   hard rules on the fact checker's verdicts (coverage, numbers, citations)
quality.py  template rules and quote matching, checked in code
prompts.py  every prompt in one place
"""

from .facts import build_fact_sheet
from .ideas import suggest_ideas
from .ocr import transcribe_pages
from .writer import generate_article

__all__ = ["build_fact_sheet", "generate_article", "suggest_ideas", "transcribe_pages"]
