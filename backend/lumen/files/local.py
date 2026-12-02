"""FileStore on the local disk (default folder: backend/data/files, FILES_DIR)."""

from pathlib import Path


class LocalFileStore:
    """Files in a folder on disk. Keys are relative paths; anything that could leave the folder is refused."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def save(self, key: str, data: bytes) -> None:
        """Store a file under its key. Written to a temporary file first, then renamed, so a reader never
        sees half a file."""
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(path)  # atomic: a reader never sees half a file

    def read(self, key: str) -> bytes | None:
        """The file's bytes, or None if nothing is stored under this key."""
        path = self._path(key)
        return path.read_bytes() if path.is_file() else None

    def _path(self, key: str) -> Path:
        """The file's path on disk. Refuses keys like "../../etc/passwd" that would leave the storage folder."""
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root.resolve()):
            raise ValueError(f"invalid file key: {key!r}")
        return path
