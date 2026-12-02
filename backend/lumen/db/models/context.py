"""The contexts table: one sender document + one receiver document."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base
from ..types import UTCDateTime

if TYPE_CHECKING:
    from .article import ArticleModel
    from .document import DocumentModel
    from .idea import ArticleIdeaModel


class ContextModel(Base):
    """A sender document + a receiver document. Read once; any number of articles are written from it."""

    __tablename__ = "contexts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    sender_document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"))
    receiver_document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)

    sender: Mapped["DocumentModel"] = relationship(foreign_keys=[sender_document_id])
    receiver: Mapped["DocumentModel"] = relationship(foreign_keys=[receiver_document_id])
    articles: Mapped[list["ArticleModel"]] = relationship(back_populates="context")
    ideas: Mapped[list["ArticleIdeaModel"]] = relationship(back_populates="context", order_by="ArticleIdeaModel.position")
