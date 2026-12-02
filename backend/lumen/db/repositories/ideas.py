"""Suggested article ideas per context (table: article_ideas)."""

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...core.ids import new_id
from ...schemas import ArticleIdea, IdeaDraft
from ..models import ArticleIdeaModel


class IdeaRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, context_id: str, drafts: list[IdeaDraft]) -> list[ArticleIdea]:
        """Append ideas after the existing ones; returns them with their new ids."""
        start = self.db.scalar(select(func.count(ArticleIdeaModel.id)).where(ArticleIdeaModel.context_id == context_id)) or 0
        now = datetime.now(UTC)
        rows = [
            ArticleIdeaModel(
                id=new_id("idea"),
                context_id=context_id,
                position=start + i,
                title=d.title,
                why=d.why,
                fact_ids=d.fact_ids,
                created_at=now,
            )
            for i, d in enumerate(drafts)
        ]
        self.db.add_all(rows)
        self.db.flush()
        return [_idea(r) for r in rows]

    def list(self, context_id: str) -> list[ArticleIdea]:
        """All ideas of a context, in the order they were suggested."""
        rows = self.db.scalars(
            select(ArticleIdeaModel).where(ArticleIdeaModel.context_id == context_id).order_by(ArticleIdeaModel.position)
        )
        return [_idea(r) for r in rows]


def _idea(row: ArticleIdeaModel) -> ArticleIdea:
    """An article_ideas row back into an ArticleIdea schema."""
    return ArticleIdea(id=row.id, title=row.title, why=row.why, fact_ids=row.fact_ids)
