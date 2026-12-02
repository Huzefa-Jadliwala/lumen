"""The articles table."""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base
from ..types import UTCDateTime

if TYPE_CHECKING:
    from .context import ContextModel


class ArticleModel(Base):
    """One written article. Its own row (not a list inside the context): history and lookups by id stay cheap,
    and two articles written at the same time cannot overwrite each other."""

    __tablename__ = "articles"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    context_id: Mapped[str] = mapped_column(ForeignKey("contexts.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    # The whole ArticleResponse (article, sources, quality report, usage): always read whole.
    data: Mapped[dict[str, Any]] = mapped_column(JSON)

    context: Mapped["ContextModel"] = relationship(back_populates="articles")
