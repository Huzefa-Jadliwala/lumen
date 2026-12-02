"""The agency's newsletter template, the quality report and the article endpoints' models."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

from .usage import TokenTotals

# --- The template (exactly as given by the agency) ----------------------------------


@dataclass(frozen=True)
class TemplateSpec:
    """The newsletter template in numbers. The JSON schema below, the rule check and the writer prompts all read it."""

    headline_max: int = 10
    lead_min: int = 30
    lead_max: int = 50
    lead_target: int = 40
    paragraphs: int = 3
    body_min: int = 180
    body_max: int = 250
    body_target: int = 215
    # Models cannot count a total well, but they can hit a per-paragraph size: 3 x 65-80 = 195-240.
    paragraph_min: int = 65
    paragraph_max: int = 80
    cta_max: int = 15


TEMPLATE = TemplateSpec()
_T = TEMPLATE


# Note: the model answers with Article, DraftArticle and FactCheckResult. Pydantic sends their docstrings and field
# descriptions to the model as part of the JSON schema, so those texts are prompt text; change them with care.


class Article(BaseModel):
    headline: str = Field(description=f"Max {_T.headline_max} words")
    lead: str = Field(description=f"{_T.lead_min} to {_T.lead_max} words")
    body: list[str] = Field(
        description=f"Exactly {_T.paragraphs} paragraphs of {_T.paragraph_min} to {_T.paragraph_max} words each; "
        f"together {_T.body_min} to {_T.body_max} words"
    )
    call_to_action: str = Field(description=f"Max {_T.cta_max} words")


ArticleField = Literal["headline", "lead", "body_1", "body_2", "body_3", "call_to_action"]


class SentenceSource(BaseModel):
    """Which facts back up one sentence. Used for review and fact checking."""

    field: ArticleField
    sentence: str
    fact_ids: list[str] = Field(description="Ids of the facts this sentence relies on; empty if it states no fact")


class DraftArticle(BaseModel):
    """What the writer returns: the article plus its own citations."""

    article: Article
    sources: list[SentenceSource]


# --- Quality checks -------------------------------------------------------------------


class ClaimCheck(BaseModel):  # the fact checker's verdict on one sentence
    field: str
    sentence: str
    verdict: Literal["supported", "unsupported", "no_factual_claim"]
    evidence_fact_ids: list[str]
    reason: str


class FactCheckResult(BaseModel):
    """What the fact-check LLM call returns."""

    checks: list[ClaimCheck]


class RuleCheck(BaseModel):
    """One template rule, checked in code."""

    rule: str
    ok: bool
    detail: str


class FactPick(BaseModel):
    """What the fact-selection LLM call returns."""

    fact_ids: list[str] = Field(description="The ids of the facts the writer needs for this angle")


class FactSelection(BaseModel):
    """The facts the writer and checker were given, when the list was long and a selection call picked them."""

    fact_ids: list[str]
    total: int  # how many facts the PDF pair has


class QualityReport(BaseModel):
    """Everything checked on the final draft. `passed` is false while any rule or claim still fails."""

    template_rules: list[RuleCheck]
    fact_checks: list[ClaimCheck]
    rounds: int
    passed: bool
    # None: the writer saw every fact (a short list, or the selection fell back to all facts).
    fact_selection: FactSelection | None = None


# --- API ------------------------------------------------------------------------------


class ArticleRequest(BaseModel):
    """Body of POST /articles: which saved PDF pair, and the editor's angle."""

    context_id: str
    prompt: str = Field(min_length=3, max_length=500, examples=["how document AI can cut customs delays"])


class ArticleResponse(BaseModel):
    """One written article, as returned by the API and stored whole in the articles table."""

    article_id: str
    context_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    sender_company: str = ""
    receiver_company: str = ""
    prompt: str
    article: Article
    sources: list[SentenceSource]
    report: QualityReport
    usage: TokenTotals = Field(default_factory=TokenTotals)


class ArticleSummary(BaseModel):
    """One row in the history list."""

    article_id: str
    context_id: str
    created_at: datetime
    headline: str
    prompt: str
    sender_company: str
    receiver_company: str
    passed: bool

    @classmethod
    def of(cls, article: ArticleResponse) -> "ArticleSummary":
        """The short version for the History list."""
        return cls(
            article_id=article.article_id,
            context_id=article.context_id,
            created_at=article.created_at,
            headline=article.article.headline,
            prompt=article.prompt,
            sender_company=article.sender_company,
            receiver_company=article.receiver_company,
            passed=article.report.passed,
        )
