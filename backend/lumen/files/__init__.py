"""Original files (uploaded PDFs, thumbnails). The database stores only their keys.

base.py    FileStore: the methods services use
local.py   a folder on disk (backend/data/files); production: Cloud Storage / S3 with the same methods
"""

from ..config import settings
from .base import FileStore
from .local import LocalFileStore

# The app's file store. Routes get it via FilesDep (api/deps.py); tests swap in a temporary folder.
file_store: FileStore = LocalFileStore(settings.files_dir)

__all__ = ["FileStore", "LocalFileStore", "file_store"]
