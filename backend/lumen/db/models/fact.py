"""The facts table: the fact sheet entries of a document."""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base

if TYPE_CHECKING:
    from .document import DocumentModel


class FactModel(Base):
    """One fact sheet entry. It belongs to the document it was read from."""

    __tablename__ = "facts"

    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True)
    label: Mapped[str] = mapped_column(String(16), primary_key=True)  # S1, R12 ...: what the writer cites
    position: Mapped[int]  # keeps the order the model gave
    statement: Mapped[str] = mapped_column(Text)
    quote: Mapped[str] = mapped_column(Text)  # exact text from the PDF; checked in code before saving
    page: Mapped[int]

    document: Mapped["DocumentModel"] = relationship(back_populates="facts")
