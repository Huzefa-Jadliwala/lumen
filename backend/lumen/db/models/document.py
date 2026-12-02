"""The documents table: one uploaded PDF."""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base
from ..types import UTCDateTime

if TYPE_CHECKING:
    from .fact import FactModel


class DocumentModel(Base):
    """One uploaded PDF: its text per page here, the original file in the file store (files/)."""

    __tablename__ = "documents"
    __table_args__ = (CheckConstraint("role IN ('sender', 'receiver')", name="role"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    role: Mapped[str] = mapped_column(String(16))
    filename: Mapped[str] = mapped_column(String(255))
    company_name: Mapped[str] = mapped_column(String(255))
    # [{number, text, ocr}]: always read whole, so one JSON column instead of a pages table.
    pages: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    # page_count and ocr_pages repeat what `pages` holds, so SQL queries (e.g. reports) need not parse the JSON.
    # The app itself counts from `pages`.
    page_count: Mapped[int]
    chunks: Mapped[int] = mapped_column(default=1)
    ocr_pages: Mapped[int] = mapped_column(default=0)
    unreadable_pages: Mapped[list[int]] = mapped_column(JSON, default=list)
    # Keys in the file store (files/): the original PDF and its page-1 thumbnail. NULL for older rows.
    file_key: Mapped[str | None] = mapped_column(String(255))
    thumbnail_key: Mapped[str | None] = mapped_column(String(255))
    # SHA-256 of the PDF's bytes, to find a file that was read before (same file + same role = reuse). NULL for older rows.
    sha256: Mapped[str | None] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)

    facts: Mapped[list["FactModel"]] = relationship(
        back_populates="document", order_by="FactModel.position", cascade="all, delete-orphan"
    )
