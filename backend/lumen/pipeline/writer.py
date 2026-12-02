"""Step 2: (for long fact lists, pick the facts first,) write the article, check it, and repair it until it passes
(or rounds run out)."""

import logging

from ..config import settings
from ..llm import LLM
from ..schemas import ClaimCheck, Context, DraftArticle, FactCheckResult, QualityReport
from . import prompts
from .claims import article_sentences, final_verdicts, find_disputes
from .quality import check_template, failed_rules, measure
from .selection import select_facts

log = logging.getLogger("lumen.pipeline")


def generate_article(llm: LLM, ctx: Context, prompt: str) -> tuple[DraftArticle, QualityReport]:
    """Write a draft for the editor's angle (`prompt`), then check and repair it at most MAX_REPAIR_ROUNDS times.
    The report says honestly whether the final draft passed, and which facts the writer saw if they were selected."""
    # Long fact lists: from here on, `ctx` holds only the facts picked for this angle (selection.py).
    ctx, selection = select_facts(llm, ctx, prompt)
    facts_text = prompts.facts_block(ctx.sender_facts, ctx.receiver_facts)
    known_ids = ctx.fact_ids

    draft = llm.structured(
        system=prompts.WRITER_SYSTEM,
        user=prompts.writer_user(facts_text, prompt),
        schema=DraftArticle,
        step="write",
    )

    rounds = 1
    while True:
        rules = check_template(draft.article)
        checks = fact_check(llm, draft, facts_text, known_ids)
        problems = failed_rules(rules)
        unsupported = [c for c in checks if c.verdict == "unsupported"]

        if (not problems and not unsupported) or rounds > settings.max_repair_rounds:
            break

        log.info("round=%d repairing: %d rule problems, %d unsupported claims", rounds, len(problems), len(unsupported))
        draft = llm.structured(
            system=prompts.WRITER_SYSTEM,
            user=prompts.repair_user(
                facts_text, prompt, draft, problems, unsupported, measure(draft.article), unused_facts(draft, ctx)
            ),
            schema=DraftArticle,
            step=f"repair_{rounds}",
        )
        rounds += 1

    passed = not problems and not unsupported
    report = QualityReport(template_rules=rules, fact_checks=checks, rounds=rounds, passed=passed, fact_selection=selection)
    return draft, report


def unused_facts(draft: DraftArticle, ctx: Context) -> list[str]:
    """Fact ids the draft does not cite yet: material to lengthen it with substance instead of filler."""
    cited = {i for s in draft.sources for i in s.fact_ids}
    return [f.id for f in ctx.receiver_facts.facts + ctx.sender_facts.facts if f.id not in cited]


def fact_check(llm: LLM, draft: DraftArticle, facts_text: str, known_ids: set[str]) -> list[ClaimCheck]:
    """An independent judge rates every sentence; then the hard rules in claims.py decide what counts.

    Sentences the rules dispute (not rated, a number rated as general wording, writer and checker disagree) get one
    focused recheck call, only when there are any. The final list has one verdict per sentence of the article.
    """
    result = llm.structured(
        system=prompts.CHECKER_SYSTEM,
        user=prompts.checker_user(facts_text, draft.article),
        schema=FactCheckResult,
        step="fact_check",
    )
    sentences = article_sentences(draft.article)
    disputes = find_disputes(sentences, result.checks, draft.sources)
    rechecks: list[ClaimCheck] = []
    if disputes:
        log.info("rechecking %d disputed sentences", len(disputes))
        rechecks = llm.structured(
            system=prompts.RECHECK_SYSTEM,
            user=prompts.recheck_user(facts_text, disputes),
            schema=FactCheckResult,
            step="fact_recheck",
        ).checks
    return final_verdicts(sentences, result.checks, rechecks, known_ids)
