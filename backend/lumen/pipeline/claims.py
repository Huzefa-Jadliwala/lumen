"""Hard rules on the fact checker's verdicts, applied in code: the model cannot argue with them.

1. Coverage: every sentence of the article needs a verdict. A sentence the checker skipped is rechecked; if it is
   still not rated, it counts as unsupported, never as fine.
2. Numbers: a sentence with a number (584,000, 12 weeks, 17 percent) can never be "general wording".
3. Agreement: if the writer cited facts for a sentence, the writer itself saw a claim there; the checker calling it
   "general wording" is a contradiction, so it is rechecked as a claim.
4. Citations: "supported" needs at least one cited fact id, and every id must exist.

Rules 1-3 first send the disputed sentences to one focused recheck call (writer.py); whatever is still wrong after
that is decided here.
"""

import re
from dataclasses import dataclass

from ..schemas import Article, ClaimCheck, SentenceSource
from .quality import normalise

# A standalone number (584,000 · 12 weeks · 2050), not a digit inside a name like "ML6".
_NUMBER = re.compile(r"\b\d")
# A sentence ends at . ! or ? followed by a space and a capital, digit, quote or bracket.
_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'“‘(])")
# The shorter of two sentences must be at least this long to count as "the same sentence, quoted partly".
_MIN_PARTIAL_MATCH_CHARS = 12


@dataclass(frozen=True)
class Sentence:
    field: str  # headline, lead, body_1..3, call_to_action (as the checker names fields)
    text: str


@dataclass(frozen=True)
class Dispute:
    sentence: Sentence
    why: str


def article_sentences(article: Article) -> list[Sentence]:
    """The article split into sentences, in reading order. Headline and call to action count as one sentence."""
    fields = [("headline", article.headline), ("lead", article.lead)]
    fields += [(f"body_{i}", p) for i, p in enumerate(article.body, 1)]
    fields.append(("call_to_action", article.call_to_action))
    out: list[Sentence] = []
    for field, text in fields:
        parts = [text.strip()] if field in ("headline", "call_to_action") else _SPLIT.split(text.strip())
        out += [Sentence(field, p.strip()) for p in parts if p.strip()]
    return out


def _norm(text: str) -> str:
    """Normalised text without the sentence's own punctuation and quotes at either end."""
    return normalise(text).strip(" .!?\"'")


def _same(a: str, b: str) -> bool:
    """Same sentence, allowing for punctuation and for one side quoting a little more or less of it."""
    x, y = _norm(a), _norm(b)
    if x == y:
        return True
    short, long = sorted((x, y), key=len)
    return len(short) >= _MIN_PARTIAL_MATCH_CHARS and short in long


def find_check(sentence: Sentence, checks: list[ClaimCheck]) -> ClaimCheck | None:
    """The checker's verdict on this sentence, if it gave one."""
    return next((c for c in checks if _same(c.sentence, sentence.text)), None)


def cited_ids(sentence: Sentence, sources: list[SentenceSource]) -> list[str]:
    """The fact ids the writer said this sentence relies on."""
    return next((s.fact_ids for s in sources if _same(s.sentence, sentence.text)), [])


def find_disputes(sentences: list[Sentence], checks: list[ClaimCheck], sources: list[SentenceSource]) -> list[Dispute]:
    """Sentences whose verdict code does not accept as it is (rules 1-3). They get one focused recheck."""
    disputes: list[Dispute] = []
    for s in sentences:
        check = find_check(s, checks)
        if check is None:
            disputes.append(Dispute(s, "the fact checker did not rate this sentence"))
        elif check.verdict == "no_factual_claim" and _NUMBER.search(s.text):
            disputes.append(Dispute(s, "it contains a number, so it states a fact"))
        elif check.verdict == "no_factual_claim" and (ids := cited_ids(s, sources)):
            disputes.append(Dispute(s, f"the writer cited facts {', '.join(ids)} for it, so it states a fact"))
    return disputes


def final_verdicts(
    sentences: list[Sentence], checks: list[ClaimCheck], rechecks: list[ClaimCheck], known_ids: set[str]
) -> list[ClaimCheck]:
    """One verdict per sentence, in article order, after the recheck and with every rule enforced."""
    final: list[ClaimCheck] = []
    for s in sentences:
        check = find_check(s, rechecks) or find_check(s, checks)
        if check is None:
            check = ClaimCheck(
                field=s.field,
                sentence=s.text,
                verdict="unsupported",
                evidence_fact_ids=[],
                reason="Not rated by the fact checker, so it counts as unsupported.",
            )
        final.append(_enforce(check.model_copy(update={"field": s.field, "sentence": s.text}), known_ids))
    # A problem the checker reported on text that is not in the article word for word stays visible.
    final += [c for c in checks if c.verdict == "unsupported" and not any(_same(c.sentence, s.text) for s in sentences)]
    return final


def _enforce(check: ClaimCheck, known_ids: set[str]) -> ClaimCheck:
    """Rules 2 and 4 on one verdict."""
    if check.verdict == "no_factual_claim" and _NUMBER.search(check.sentence):
        return check.model_copy(
            update={"verdict": "unsupported", "reason": "Contains a number but cites no fact. " + check.reason}
        )
    if check.verdict == "supported" and (not check.evidence_fact_ids or any(i not in known_ids for i in check.evidence_fact_ids)):
        return check.model_copy(
            update={
                "verdict": "unsupported",
                "reason": f"Cited facts not in the fact sheets ({check.evidence_fact_ids}). " + check.reason,
            }
        )
    return check
