"""The original files of a document: the uploaded PDF and its page-1 thumbnail."""

from sqlalchemy.orm import Session

from ..core.errors import NotFoundError
from ..db.repositories import ContextRepository
from ..files import FileStore


def document_pdf(db: Session, files: FileStore, document_id: str) -> tuple[bytes, str]:
    """(PDF bytes, original filename)."""
    doc = ContextRepository(db).get_document(document_id)
    data = _read(files, doc.file_key if doc else None)
    if doc is None or data is None:
        raise NotFoundError("No stored PDF for this document (uploaded before original files were kept)")
    return data, doc.filename


def document_thumbnail(db: Session, files: FileStore, document_id: str) -> bytes:
    """Page 1 as PNG bytes."""
    doc = ContextRepository(db).get_document(document_id)
    data = _read(files, doc.thumbnail_key if doc else None)
    if data is None:
        raise NotFoundError("No thumbnail for this document")
    return data


def _read(files: FileStore, key: str | None) -> bytes | None:
    """The stored file, or None when the document has no such file."""
    return files.read(key) if key else None
