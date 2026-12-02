"""Articles, stored whole as JSON (table: articles)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from ...schemas import ArticleResponse
from ..models import ArticleModel


class ArticleRepository:
    """Reads and writes articles inside the caller's session (one per request)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, article: ArticleResponse) -> None:
        """Save a finished article. The whole response is stored as JSON, so reading it back gives exactly what
        the user saw."""
        self.db.add(
            ArticleModel(
                id=article.article_id,
                context_id=article.context_id,
                created_at=article.created_at,
                data=article.model_dump(mode="json"),
            )
        )
        self.db.flush()

    def get(self, article_id: str) -> ArticleResponse | None:
        """The saved article, or None if the id does not exist."""
        row = self.db.get(ArticleModel, article_id)
        return ArticleResponse.model_validate(row.data) if row else None

    def list(self) -> list[ArticleResponse]:
        """Newest first."""
        rows = self.db.scalars(select(ArticleModel).order_by(ArticleModel.created_at.desc()))
        return [ArticleResponse.model_validate(r.data) for r in rows]
