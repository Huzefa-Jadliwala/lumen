"""Create, list and read articles, and render them as PDF."""

from sqlalchemy.orm import Session

from ..core.errors import NotFoundError
from ..core.ids import new_id
from ..db.repositories import ArticleRepository
from ..documents import render_article_pdf
from ..llm import LLM, track_usage
from ..pipeline import generate_article
from ..schemas import ArticleRequest, ArticleResponse, ArticleSummary
from .contexts import get_context


def create_article(llm: LLM, db: Session, request: ArticleRequest) -> ArticleResponse:
    """Write an article from a saved context: the PDFs are not read again."""
    ctx = get_context(db, request.context_id)
    with track_usage() as usage:
        draft, report = generate_article(llm, ctx, request.prompt)

    article = ArticleResponse(
        article_id=new_id("art"),
        context_id=ctx.context_id,
        sender_company=ctx.sender_facts.company_name,
        receiver_company=ctx.receiver_facts.company_name,
        prompt=request.prompt,
        article=draft.article,
        sources=draft.sources,
        report=report,
        usage=usage,
    )
    ArticleRepository(db).add(article)
    return article


def list_articles(db: Session) -> list[ArticleSummary]:
    """History, newest first."""
    return [ArticleSummary.of(a) for a in ArticleRepository(db).list()]


def get_article(db: Session, article_id: str) -> ArticleResponse:
    """The saved article, or NotFoundError."""
    article = ArticleRepository(db).get(article_id)
    if article is None:
        raise NotFoundError("Unknown article_id")
    return article


def article_pdf(db: Session, article_id: str) -> bytes:
    """The newsletter PDF with a sources page. If the PDF pair is gone, the sources page lists fact ids only."""
    article = get_article(db, article_id)
    try:
        context = get_context(db, article.context_id)
    except NotFoundError:
        context = None
    return render_article_pdf(article, context)
