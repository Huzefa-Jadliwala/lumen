"""Quality rules checked in code: template word counts and quote matching (never trust the model to count)."""

import re
import unicodedata
from dataclasses import dataclass

from ..schemas import TEMPLATE, Article, RuleCheck

# A word: letters, digits, apostrophes and hyphens ("state-of-the-art" and "it's" are one word each).
WORD_RE = re.compile(r"[\w'’-]+", re.UNICODE)
# Typographic quotes and dashes -> plain ones; soft hyphens (invisible in the PDF) removed.
_TYPOGRAPHIC = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "\u00ad": None})


@dataclass(frozen=True)
class Lengths:
    """Word counts of one article, measured in code."""

    headline: int
    lead: int
    paragraphs: list[int]
    cta: int

    @property
    def body(self) -> int:
        """Total words of the body paragraphs."""
        return sum(self.paragraphs)


def count_words(text: str) -> int:
    """Count words like a word processor: "AI-driven" and "DHL's" are one word each."""
    return len(WORD_RE.findall(text))


def measure(article: Article) -> Lengths:
    """Word counts of every part of the article."""
    return Lengths(
        headline=count_words(article.headline),
        lead=count_words(article.lead),
        paragraphs=[count_words(p) for p in article.body if p.strip()],
        cta=count_words(article.call_to_action),
    )


def check_template(article: Article) -> list[RuleCheck]:
    """Check the agency template in code, not by the model: headline, lead, 3 body paragraphs and their
    total, call to action. One RuleCheck per rule, with the measured count."""
    t, n = TEMPLATE, measure(article)
    return [
        RuleCheck(
            rule=f"headline: max {t.headline_max} words", ok=1 <= n.headline <= t.headline_max, detail=f"{n.headline} words"
        ),
        RuleCheck(
            rule=f"lead: {t.lead_min} to {t.lead_max} words", ok=t.lead_min <= n.lead <= t.lead_max, detail=f"{n.lead} words"
        ),
        RuleCheck(
            rule=f"body: exactly {t.paragraphs} paragraphs",
            ok=len(article.body) == t.paragraphs and len(n.paragraphs) == t.paragraphs,
            detail=f"{len(article.body)} paragraphs",
        ),
        RuleCheck(
            rule=f"body: {t.body_min} to {t.body_max} words in total",
            ok=t.body_min <= n.body <= t.body_max,
            detail=f"{n.body} words",
        ),
        RuleCheck(rule=f"call_to_action: max {t.cta_max} words", ok=1 <= n.cta <= t.cta_max, detail=f"{n.cta} words"),
    ]


def failed_rules(checks: list[RuleCheck]) -> list[RuleCheck]:
    """Only the rules that failed (what the repair step has to fix)."""
    return [c for c in checks if not c.ok]


def normalise(text: str) -> str:
    """Lower-case, unify quotes/dashes and collapse whitespace for quote matching."""
    text = unicodedata.normalize("NFKC", text).lower().translate(_TYPOGRAPHIC)
    # PDFs often break words at line ends: "logis-\ntics"
    text = re.sub(r"-\s*\n\s*", "", text)
    return re.sub(r"\s+", " ", text).strip()


def quote_in_source(quote: str, source_text: str) -> bool:
    """A fact's quote must really appear in the PDF text. Stops invented 'evidence'."""
    q = normalise(quote)
    return bool(q) and q in normalise(source_text)
