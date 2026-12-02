"""The article_ideas table: suggested angles per context."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base
from ..types import UTCDateTime

if TYPE_CHECKING:
    from .context import ContextModel


class ArticleIdeaModel(Base):
    """A suggested angle for an article, grounded in facts of the context. "More ideas" adds rows."""

    __tablename__ = "article_ideas"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    context_id: Mapped[str] = mapped_column(ForeignKey("contexts.id", ondelete="CASCADE"), index=True)
    position: Mapped[int]  # order shown in the UI
    title: Mapped[str] = mapped_column(String(200))
    why: Mapped[str] = mapped_column(Text)
    fact_ids: Mapped[list[str]] = mapped_column(JSON)  # S1, R4 ...: all checked to exist
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)

    context: Mapped["ContextModel"] = relationship(back_populates="ideas")
