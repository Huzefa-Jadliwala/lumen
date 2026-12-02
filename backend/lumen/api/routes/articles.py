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
    """Step 4 (Get the article): write a fact-checked article for a saved pair and the editor's angle.

    The PDFs are not read again; the writer sees only the saved facts. Steps:
    - more than 40 facts? one AI call first picks about 25 that fit the angle;
    - the writer drafts the article in the fixed template, citing fact ids per sentence;
    - code checks the template (word counts, 3 paragraphs); an AI checker rates every sentence; hard rules in
      code check those ratings (numbers, citations, agreement); disputed sentences get one recheck;
    - problems left? targeted repair, at most 2 rounds.

    Returns the article, a quality report (`passed`, and the reasons when it did not pass) and token usage.
    A failed check is returned, never hidden. Usually 3 to 9 AI calls.
    Errors: 404 unknown context_id · 422 angle shorter than 3 characters · 502 AI provider failed.
    """
    return service.create_article(llm, db, request)


@router.get("", response_model=list[ArticleSummary])
def list_articles(db: DbDep) -> list[ArticleSummary]:
    """History drawer: every article written so far, newest first (headline, companies, passed or not).
    No AI calls."""
    return service.list_articles(db)


# Registered before "/{article_id}" so "/articles/x.pdf" is not caught by it.
@router.get("/{article_id}.pdf", response_class=Response, responses=PDF_CONTENT)
def article_pdf(article_id: str, db: DbDep) -> Response:
    """ "Download PDF" on step 4: the article as a newsletter PDF, built with reportlab.

    - page 1 is client-ready: the sender's band and the article, nothing internal;
    - page 2 on is the fact check for the editor: every sentence, its facts, the quote, file and page;
    - an article that did not pass gets a "DRAFT - NEEDS EDITOR REVIEW" watermark on every page.

    No AI calls. Error: 404 unknown article_id.
    """
    return pdf_response(service.article_pdf(db, article_id), f"{article_id}.pdf")


@router.get("/{article_id}", response_model=ArticleResponse)
def get_article(article_id: str, db: DbDep) -> ArticleResponse:
    """Step 4, opening a saved article (e.g. from History): the article as it was stored.

    Includes the quality report, every sentence's verdict with its cited facts (the evidence view) and the
    token usage. No AI calls. Error: 404 unknown article_id.
    """
    return service.get_article(db, article_id)
