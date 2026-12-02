"""Before writing from a long fact list: pick the facts that fit the editor's angle.

A long PDF pair can give hundreds of facts. The writer, the fact checker, the recheck and every repair read the
whole list, so one call first picks about SELECTED_FACTS_TARGET facts for the angle and the later calls read only
those: fewer tokens in total, and a writer and checker that focus on what matters.

- Runs only above SELECT_FACTS_ABOVE facts. A short list is sent whole: selecting would cost a call and save nothing.
- Code checks the answer: only existing ids, and at least SELECTED_FACTS_MIN_PER_COMPANY per company.
- Never worse than without it: if the call fails or the pick is too thin, the writer gets every fact.
- Fact ids are kept (no renumbering), so citations still point to the facts and quotes the editor reviewed.

At scale, embeddings would replace this call: one vector per fact at upload, then a cheap similarity search per
article instead of a model reading every fact. A call needs no extra infrastructure, which suits the POC.
"""

import logging

from ..config import settings
from ..llm import LLM
from ..schemas import FACT_ID_PREFIX, Context, FactPick, FactSelection, FactSheet
from . import prompts

log = logging.getLogger("lumen.pipeline")


def select_facts(llm: LLM, ctx: Context, prompt: str) -> tuple[Context, FactSelection | None]:
    """The context with only the facts for this angle, and what was selected. Short lists: unchanged, None."""
    total = len(ctx.fact_ids)
    if total <= settings.select_facts_above:
        return ctx, None

    try:
        answer = llm.structured(
            system=prompts.SELECT_SYSTEM,
            user=prompts.select_user(
                prompts.facts_block(ctx.sender_facts, ctx.receiver_facts),
                prompt,
                settings.selected_facts_target,
                settings.selected_facts_min_per_company,
            ),
            schema=FactPick,
            step="select_facts",
        )
    except Exception:  # selection is an optimisation: without it the writer simply gets every fact
        log.warning("fact selection failed; the writer gets all %d facts", total, exc_info=True)
        return ctx, None

    picked = {i.strip() for i in answer.fact_ids} & ctx.fact_ids
    if not _enough_per_company(picked, ctx):
        log.warning("fact selection too thin (%d of %d facts); the writer gets all facts", len(picked), total)
        return ctx, None

    selected = ctx.model_copy(
        update={
            "sender_facts": _only(ctx.sender_facts, picked),
            "receiver_facts": _only(ctx.receiver_facts, picked),
        }
    )
    log.info("fact selection: the writer gets %d of %d facts", len(picked), total)
    return selected, FactSelection(fact_ids=sorted(selected.fact_ids, key=_reading_order), total=total)


def _enough_per_company(picked: set[str], ctx: Context) -> bool:
    """At least the minimum from each company (or all of its facts, if it has fewer)."""
    for prefix, sheet in ((FACT_ID_PREFIX["sender"], ctx.sender_facts), (FACT_ID_PREFIX["receiver"], ctx.receiver_facts)):
        needed = min(settings.selected_facts_min_per_company, len(sheet.facts))
        if sum(i.startswith(prefix) for i in picked) < needed:
            return False
    return True


def _only(sheet: FactSheet, ids: set[str]) -> FactSheet:
    """The fact sheet with only these facts, in their original order and with their original ids."""
    return sheet.model_copy(update={"facts": [f for f in sheet.facts if f.id in ids]})


def _reading_order(fact_id: str) -> tuple[str, int]:
    """S1, S2 ... S10, then R1 ... (S before R, numbers as numbers)."""
    return ("0" if fact_id.startswith(FACT_ID_PREFIX["sender"]) else "1", int(fact_id[1:]))
