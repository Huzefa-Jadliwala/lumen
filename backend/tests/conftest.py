"""Shared test setup. Tests never call a real model: FakeLLM returns fixed answers."""

import io
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from pydantic import BaseModel
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from lumen.api.deps import get_db, get_files
from lumen.db import Database
from lumen.db.base import Base
from lumen.files import LocalFileStore
from lumen.llm import set_llm
from lumen.main import app
from lumen.pipeline.claims import article_sentences
from lumen.schemas import Article, ClaimCheck, DraftArticle, Fact, FactCheckResult, FactSheet, IdeaDraft, IdeaList

SENDER_TEXT = "Acme AI builds document AI. Acme AI reads customs forms in seconds."
RECEIVER_TEXT = "GlobalShip moves parcels in 200 countries. Customs checks slow down GlobalShip."


def make_pdf(text: str) -> bytes:
    """A one-page text PDF, one sentence per line."""
    return make_multipage_pdf([text])


def make_multipage_pdf(pages: list[str]) -> bytes:
    """A text PDF with one page per string, one sentence per line."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    for text in pages:
        y = 800
        for sentence in text.split(". "):
            c.drawString(50, y, sentence)
            y -= 20
        c.showPage()
    c.save()
    return buf.getvalue()


def make_scanned_pdf(text: str) -> bytes:
    """A one-page PDF that is only a picture of the text (no text layer), like a scan."""
    image = Image.new("RGB", (1200, 400), "white")
    ImageDraw.Draw(image).text((40, 40), text, fill="black")
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.drawImage(ImageReader(image), 40, 500, width=500, height=170)
    c.save()
    return buf.getvalue()


def words(n: int, word: str = "word") -> str:
    """`n` copies of `word`: text with an exact word count."""
    return " ".join([word] * n)


GOOD_ARTICLE = Article(
    headline="Faster customs for GlobalShip with document AI",
    lead=words(40),
    body=[words(70), words(70), words(70)],
    call_to_action="Talk to Acme AI about faster customs checks",
)
BAD_ARTICLE = GOOD_ARTICLE.model_copy(update={"body": [words(70), words(70)]})  # only 2 paragraphs


class FakeLLM:
    """Answers each pipeline step by its schema. `drafts` are returned by the writer in order.
    `ocr_text` is what it "reads" on a scanned page image."""

    def __init__(
        self, drafts: list[Article] | None = None, unsupported_first: bool = False, ocr_text: str = RECEIVER_TEXT
    ) -> None:
        self.drafts = list(drafts or [])
        self.unsupported_first = unsupported_first
        self.ocr_text = ocr_text
        self.calls: list[str] = []

    def read_image(self, *, prompt: str, image: bytes, media_type: str, step: str) -> str:
        assert image.startswith(b"\x89PNG") and media_type == "image/png"
        self.calls.append(step)
        return self.ocr_text

    def structured(self, *, system: str, user: str, schema: type[BaseModel], step: str) -> BaseModel:
        self.calls.append(step)
        if schema is FactSheet:
            if "SENDER" in user:
                return FactSheet(
                    company_name="Acme AI",
                    facts=[
                        Fact(id="S1", statement="Acme AI builds document AI", quote="Acme AI builds document AI", page=1),
                        Fact(id="S2", statement="Invented award", quote="won the Nobel prize", page=1),  # not in the PDF
                    ],
                )
            return FactSheet(
                company_name="GlobalShip",
                facts=[
                    Fact(
                        id="R1",
                        statement="Customs checks slow GlobalShip down",
                        quote="Customs checks slow down GlobalShip",
                        page=1,
                    ),
                ],
            )
        if schema is IdeaList:
            n = self.calls.count("ideas")
            return IdeaList(
                ideas=[
                    IdeaDraft(title=f"Faster customs, idea {n}", why="R1 meets S1", fact_ids=["S1", "R1"]),
                    IdeaDraft(title="Invented support", why="x", fact_ids=["S1", "R99"]),  # R99 does not exist: dropped
                    IdeaDraft(title="Sender only", why="x", fact_ids=["S1"]),  # no receiver fact: dropped
                ]
            )
        if schema is DraftArticle:
            return DraftArticle(article=self.drafts.pop(0), sources=[])
        if schema is FactCheckResult:
            # Rates every sentence of the article it is given, like the real checker should.
            article = Article.model_validate_json(user.split("ARTICLE:\n", 1)[1])
            bad = self.unsupported_first and self.calls.count("fact_check") == 1
            return FactCheckResult(
                checks=[
                    ClaimCheck(
                        field=s.field,
                        sentence=s.text,
                        verdict="unsupported" if bad and s.field == "lead" else "supported",
                        evidence_fact_ids=["S1"],
                        reason="test",
                    )
                    for s in article_sentences(article)
                ]
            )
        raise AssertionError(f"unexpected schema {schema}")


def make_database(path: Path) -> Database:
    """A fresh SQLite file with all tables (from the models; test_repositories.py checks the migrations match)."""
    db = Database(f"sqlite:///{path}")
    Base.metadata.create_all(db.engine)
    return db


@pytest.fixture(autouse=True)
def test_db(tmp_path: Path) -> Iterator[Database]:
    """Every test gets its own empty database (a real SQLite file, same repositories as the app) and no model."""
    db = make_database(tmp_path / "test.db")

    def session_for_test() -> Iterator[Session]:
        with db.session() as session:
            yield session

    app.dependency_overrides[get_db] = session_for_test
    app.dependency_overrides[get_files] = lambda: LocalFileStore(tmp_path / "files")
    set_llm(None)
    yield db
    app.dependency_overrides.clear()
    set_llm(None)
    db.engine.dispose()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def fake_llm() -> FakeLLM:
    fake = FakeLLM([GOOD_ARTICLE])
    set_llm(fake)
    return fake


def upload_pdfs(client: TestClient, sender: bytes | None = None, receiver: bytes | None = None) -> httpx.Response:
    """POST /api/contexts with the given PDFs (default: the small Acme AI / GlobalShip pair)."""
    files = {
        "sender_pdf": ("sender.pdf", sender if sender is not None else make_pdf(SENDER_TEXT), "application/pdf"),
        "receiver_pdf": ("receiver.pdf", receiver if receiver is not None else make_pdf(RECEIVER_TEXT), "application/pdf"),
    }
    return client.post("/api/contexts", files=files)
