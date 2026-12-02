"""The newsletter PDF: watermark only when the checks failed, a sources page with the quotes."""

import io

from pypdf import PdfReader

from lumen.documents import render_article_pdf
from lumen.schemas import ArticleResponse, ClaimCheck, QualityReport

from .conftest import GOOD_ARTICLE


def article(passed: bool) -> ArticleResponse:
    return ArticleResponse(
        article_id="art_test",
        context_id="ctx_test",
        sender_company="Acme AI",
        receiver_company="GlobalShip",
        prompt="faster customs",
        article=GOOD_ARTICLE,
        sources=[],
        report=QualityReport(
            template_rules=[],
            fact_checks=[
                ClaimCheck(field="lead", sentence="word word", verdict="supported", evidence_fact_ids=["S1"], reason="ok"),
                ClaimCheck(
                    field="body_1",
                    sentence="won a prize",
                    verdict="supported" if passed else "unsupported",
                    evidence_fact_ids=["S1"] if passed else [],
                    reason="not in the facts",
                ),
            ],
            rounds=1,
            passed=passed,
        ),
    )


def page_texts(pdf: bytes) -> list[str]:
    return [p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages]


def test_page_one_is_client_ready_and_the_fact_check_follows():
    pages = page_texts(render_article_pdf(article(passed=True)))
    assert len(pages) == 2
    assert "Acme AI" in pages[0] and "NEWSLETTER FOR GLOBALSHIP" in pages[0]
    # Nothing internal on the page that goes to the client.
    assert not any(word in pages[0] for word in ("Fact", "Lumen", "Sources", "DRAFT"))
    assert "FACT CHECK" in pages[1] and "Fact-checked" in pages[1] and "2 of 2 factual sentences" in pages[1]
    assert "Sources" in pages[1] and "won a prize" in pages[1]


def test_failed_article_is_marked_as_draft_on_every_page():
    pages = page_texts(render_article_pdf(article(passed=False)))
    assert all("DRAFT" in p and "NEEDS EDITOR REVIEW" in p for p in pages)
    assert "Needs editor review" in pages[1] and "1 of 2 factual sentences" in pages[1]
    assert "NOT BACKED" in pages[1]
