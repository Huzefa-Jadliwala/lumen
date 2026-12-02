"""Merge the fact sheets of several chunks into one, without duplicates.

Duplicates come from two places, and both are found by comparing normalised text (no embeddings needed):
- the shared overlap page: two calls read the same page. The quote is copied from the PDF, so it is the same text,
  but one call may quote the whole sentence and the other only part of it ("contained" below);
- facts a document repeats: the same statement twice.
Facts that say the same thing in different words are not merged. That needs embeddings, and a similarity merge
can fuse facts whose numbers differ ("140 experts" vs "14 experts"), so it waits for a number guard and an eval set.
"""

import re
from collections import Counter

from ..schemas import Fact, FactSheet
from .quality import normalise

# A quote this short ("Acme", "in Ghent") appears inside many others; only longer quotes count as "contained".
MIN_CONTAINED_QUOTE_WORDS = 4


def merge_fact_sheets(sheets: list[FactSheet], prefix: str) -> FactSheet:
    """One fact per duplicate group (the one with the longest quote), in reading order, numbered again: S1, S2 ..."""
    kept: list[Fact] = []
    for sheet in sheets:
        for fact in sheet.facts:
            twin = next((i for i, k in enumerate(kept) if _is_duplicate(fact, k)), None)
            if twin is None:
                kept.append(fact)
            elif len(_key(fact.quote)) > len(_key(kept[twin].quote)):
                kept[twin] = fact  # same fact, but more of the sentence: more context for the writer

    facts = [f.model_copy(update={"id": f"{prefix}{i}"}) for i, f in enumerate(kept, start=1)]
    return FactSheet(company_name=_most_common_name(sheets), facts=facts)


def _is_duplicate(a: Fact, b: Fact) -> bool:
    """Same statement, same quote, or one quote is part of the other."""
    if _key(a.statement) == _key(b.statement):
        return True
    return _contains(_key(a.quote), _key(b.quote))


def _contains(x: str, y: str) -> bool:
    """True when the shorter quote appears in the longer one as whole words (so "140 experts" is not found
    inside "1140 experts"), and the shorter one is long enough to mean something on its own."""
    short, long = sorted((x, y), key=len)
    if short == long:
        return True
    return len(short.split()) >= MIN_CONTAINED_QUOTE_WORDS and f" {short} " in f" {long} "


def _key(text: str) -> str:
    """Compare text ignoring case, spacing and punctuation: "Acme has 140 experts." == "acme has 140 experts"."""
    return re.sub(r"[^\w\s]", "", normalise(text)).strip()


def _most_common_name(sheets: list[FactSheet]) -> str:
    """Chunks without the company name in them may guess or leave it empty; the majority wins."""
    names = Counter(s.company_name.strip() for s in sheets if s.company_name.strip())
    return names.most_common(1)[0][0] if names else ""
