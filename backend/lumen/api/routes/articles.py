"""POST /api/articles plus history, one article and its PDF."""

from fastapi import APIRouter
from fastapi.responses import Response

from ...schemas import ArticleRequest, ArticleResponse, ArticleSummary
from ...services import articles as service
from ..deps import DbDep, LLMDep
from ..responses import PDF_CONTENT, pdf_response

router = APIRouter(prefix="/articles", tags=["articles"])


@router.post("", response_model=ArticleResponse, status_code=201)
def create_article(request: ArticleRequest, llm: LLMDep, db: DbDep) -> ArticleResponse:
    """Write an article for a context and a short angle. Returns the template JSON and a quality report."""
    return service.create_article(llm, db, request)


@router.get("", response_model=list[ArticleSummary])
def list_articles(db: DbDep) -> list[ArticleSummary]:
    """History, newest first."""
    return service.list_articles(db)


# Registered before "/{article_id}" so "/articles/x.pdf" is not caught by it.
@router.get("/{article_id}.pdf", response_class=Response, responses=PDF_CONTENT)
def article_pdf(article_id: str, db: DbDep) -> Response:
    """The article rendered as a newsletter PDF: page 1 for the client, then the fact check."""
    return pdf_response(service.article_pdf(db, article_id), f"{article_id}.pdf")


@router.get("/{article_id}", response_model=ArticleResponse)
def get_article(article_id: str, db: DbDep) -> ArticleResponse:
    """One article with its sources, quality report and token usage."""
    return service.get_article(db, article_id)
