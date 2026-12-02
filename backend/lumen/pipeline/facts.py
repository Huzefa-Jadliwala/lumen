"""Step 1: turn one PDF's text into a fact sheet with verified quotes.

Short PDF: one call for the whole text. Long PDF: one call per chunk (documents/chunker.py), run in parallel,
then the facts are merged and numbered again (merge.py). Either way, every fact must quote the text it came from.
"""

import logging

from ..llm import LLM
from ..schemas import FACT_ID_PREFIX, Chunk, FactSheet, Role
from . import prompts
from .merge import merge_fact_sheets
from .parallel import run_parallel
from .quality import quote_in_source

log = logging.getLogger("lumen.pipeline")


def build_fact_sheet(llm: LLM, role: Role, chunks: list[Chunk]) -> FactSheet:
    """The fact sheet of one document, read from its chunks (one model call per chunk)."""
    prefix = FACT_ID_PREFIX[role]
    if len(chunks) == 1:
        return _extract(llm, role, prefix, chunks[0], step=f"facts_{role}")

    def read_chunk(numbered: tuple[int, Chunk]) -> FactSheet:
        """Extract the facts of one chunk; the chunks run at the same time."""
        number, chunk = numbered
        return _extract(llm, role, prefix, chunk, step=f"facts_{role}_chunk{number}", part=(number, len(chunks)))

    sheets = run_parallel(read_chunk, list(enumerate(chunks, start=1)))
    merged = merge_fact_sheets(sheets, prefix)
    log.info(
        "role=%s chunks=%d facts_before_merge=%d facts_after_merge=%d",
        role,
        len(chunks),
        sum(len(s.facts) for s in sheets),
        len(merged.facts),
    )
    return merged


def _extract(llm: LLM, role: Role, prefix: str, chunk: Chunk, step: str, part: tuple[int, int] | None = None) -> FactSheet:
    """One model call on one chunk; `part` = (n, total) when the document is read in several chunks."""
    text = chunk.text
    sheet = llm.structured(
        system=prompts.FACT_SYSTEM,
        user=prompts.fact_user(role, prefix, text, part=part, pages=(chunk.first_page, chunk.last_page)),
        schema=FactSheet,
        step=step,
    )
    # Keep only facts whose quote really is in this text. This removes any fact the model
    # "remembered" from training data instead of reading it.
    kept = [f for f in sheet.facts if f.id.startswith(prefix) and quote_in_source(f.quote, text)]
    dropped = len(sheet.facts) - len(kept)
    if dropped:
        log.info("step=%s dropped %d facts without a matching quote", step, dropped)
    return FactSheet(company_name=sheet.company_name, facts=kept)
