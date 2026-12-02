"""FastAPI dependencies shared by the routes."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from ..db import database
from ..files import FileStore, file_store
from ..llm import LLM, get_llm

# Resolves the configured model, or answers 503 (LLMNotConfiguredError) when no key is set.
LLMDep = Annotated[LLM, Depends(get_llm)]


def get_db() -> Iterator[Session]:
    """One database session per request: committed when the request succeeds, rolled back when it fails."""
    with database.session() as session:
        yield session


DbDep = Annotated[Session, Depends(get_db)]


def get_files() -> FileStore:
    """Where original PDFs and thumbnails are kept (a folder now, Cloud Storage in production)."""
    return file_store


FilesDep = Annotated[FileStore, Depends(get_files)]
