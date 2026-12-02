"""Repositories on a real SQLite file, the migrations, and data surviving a restart."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from lumen.db import Database
from lumen.db.base import Base
from lumen.db.migrate import upgrade_to_latest
from lumen.db.repositories import ArticleRepository, ContextRepository
from lumen.schemas import (
    ArticleResponse,
    Context,
    Fact,
    FactSheet,
    Page,
    QualityReport,
    SourceDocument,
)

from .conftest import GOOD_ARTICLE, make_database


def make_context(context_id: str = "ctx_1") -> Context:
    return Context(
        context_id=context_id,
        sender=SourceDocument(role="sender", filename="acme.pdf", pages=[Page(number=1, text="Acme AI builds document AI.")]),
        receiver=SourceDocument(
            role="receiver",
            filename="globalship.pdf",
            pages=[Page(number=1, text="GlobalShip moves parcels."), Page(number=3, text="Customs is slow.", ocr=True)],
            chunks=2,
            unreadable_pages=[2],
        ),
        sender_facts=FactSheet(
            company_name="Acme AI",
            facts=[
                Fact(id="S1", statement="Acme AI builds document AI.", quote="Acme AI builds document AI", page=1),
                Fact(id="S2", statement="Acme AI is fast.", quote="builds", page=1),
            ],
        ),
        receiver_facts=FactSheet(
            company_name="GlobalShip",
            facts=[Fact(id="R1", statement="Customs is slow.", quote="Customs is slow", page=3)],
        ),
    )


def make_article(article_id: str, minutes_ago: int = 0) -> ArticleResponse:
    return ArticleResponse(
        article_id=article_id,
        context_id="ctx_1",
        created_at=datetime.now(UTC) - timedelta(minutes=minutes_ago),
        sender_company="Acme AI",
        receiver_company="GlobalShip",
        prompt="customs",
        article=GOOD_ARTICLE,
        sources=[],
        report=QualityReport(template_rules=[], fact_checks=[], rounds=1, passed=True),
    )


def test_migrations_build_exactly_the_tables_of_the_models(tmp_path: Path):
    url = f"sqlite:///{tmp_path / 'sub' / 'lumen.db'}"  # the folder does not exist yet
    upgrade_to_latest(url)
    upgrade_to_latest(url)  # running again (every app start) changes nothing
    db = Database(url)
    with db.engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert diff == [], f"models and migrations differ; run `alembic revision --autogenerate`: {diff}"


def test_context_round_trip_keeps_documents_facts_and_how_they_were_read(test_db: Database):
    ctx = make_context()
    with test_db.session() as db:
        ContextRepository(db).add(ctx)
    with test_db.session() as db:
        assert ContextRepository(db).get("ctx_1") == ctx
        assert ContextRepository(db).get("ctx_unknown") is None


def test_list_summaries_counts_articles_and_facts(test_db: Database):
    with test_db.session() as db:
        ContextRepository(db).add(make_context())
        ArticleRepository(db).add(make_article("art_1"))
        ArticleRepository(db).add(make_article("art_2"))
    with test_db.session() as db:
        [summary] = ContextRepository(db).list_summaries()
    assert (summary.context_id, summary.articles) == ("ctx_1", 2)
    assert (summary.sender.company, summary.sender.facts) == ("Acme AI", 2)
    assert (summary.receiver.pages, summary.receiver.chunks, summary.receiver.ocr_pages) == (2, 2, 1)
    assert summary.receiver.unreadable_pages == [2]


def test_articles_newest_first(test_db: Database):
    old = make_article("art_old", minutes_ago=10)
    with test_db.session() as db:
        ContextRepository(db).add(make_context())
        ArticleRepository(db).add(old)
        ArticleRepository(db).add(make_article("art_new"))
    with test_db.session() as db:
        assert [a.article_id for a in ArticleRepository(db).list()] == ["art_new", "art_old"]
        assert ArticleRepository(db).get("art_old") == old  # including the UTC time zone
        assert ArticleRepository(db).get("art_unknown") is None


def test_failed_request_writes_nothing(test_db: Database):
    try:
        with test_db.session() as db:
            ContextRepository(db).add(make_context())
            raise RuntimeError("the model failed halfway")
    except RuntimeError:
        pass
    with test_db.session() as db:
        assert ContextRepository(db).list_summaries() == []


def test_everything_survives_a_restart(tmp_path: Path):
    path = tmp_path / "lumen.db"
    first = make_database(path)
    ctx = make_context()
    with first.session() as db:
        ContextRepository(db).add(ctx)
        ArticleRepository(db).add(make_article("art_1"))
    first.engine.dispose()

    second = Database(f"sqlite:///{path}")  # what the app gets after a restart
    with second.session() as db:
        assert ContextRepository(db).get("ctx_1") == ctx
        assert [a.article_id for a in ArticleRepository(db).list()] == ["art_1"]
