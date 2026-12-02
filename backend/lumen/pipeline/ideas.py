"""Article ideas: angles the two fact sheets can support, so the editor does not start from a blank line.

An idea is kept only if every fact id it cites exists and it cites at least one sender and one receiver fact.
That keeps ideas grounded in the PDFs (an angle the PDFs cannot support makes a weak, drifting article).
"""

import logging

from ..llm import LLM
from ..schemas import FACT_ID_PREFIX, Context, IdeaDraft, IdeaList
from . import prompts
from .quality import normalise

log = logging.getLogger("lumen.pipeline")


def suggest_ideas(llm: LLM, ctx: Context, count: int, existing: list[str]) -> list[IdeaDraft]:
    """Up to `count` new grounded ideas; `existing` holds the titles already suggested, so none is repeated."""
    answer = llm.structured(
        system=prompts.IDEAS_SYSTEM,
        user=prompts.ideas_user(prompts.facts_block(ctx.sender_facts, ctx.receiver_facts), count, existing),
        schema=IdeaList,
        step="ideas",
    )
    known = ctx.fact_ids
    seen = {normalise(t) for t in existing}
    kept: list[IdeaDraft] = []
    for idea in answer.ideas:
        ids = [i.strip() for i in idea.fact_ids]
        key = normalise(idea.title)
        if _is_grounded(ids, known) and key and key not in seen:
            seen.add(key)
            kept.append(idea.model_copy(update={"fact_ids": ids}))
    if len(kept) < len(answer.ideas):
        log.info("ideas: kept %d of %d (ungrounded or repeated ones dropped)", len(kept), len(answer.ideas))
    return kept[:count]


def _is_grounded(ids: list[str], known: set[str]) -> bool:
    """Every cited id exists, and at least one is a sender fact and one a receiver fact."""
    cites = {prefix: any(i.startswith(prefix) for i in ids) for prefix in FACT_ID_PREFIX.values()}
    return bool(ids) and set(ids) <= known and all(cites.values())
