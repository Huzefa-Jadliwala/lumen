"""The FileStore interface: what services need from a place that keeps files."""

from typing import Protocol


class FileStore(Protocol):
    """Keeps bytes under a key. Local folder now (local.py); Cloud Storage / S3 later with the same two methods."""

    def save(self, key: str, data: bytes) -> None:
        """Store `data` under `key`, e.g. "documents/doc_ab12.pdf". Overwrites."""
        ...

    def read(self, key: str) -> bytes | None:
        """The stored bytes, or None when there is no such file."""
        ...
