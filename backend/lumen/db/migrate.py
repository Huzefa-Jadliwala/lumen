"""Apply the Alembic migrations (backend/migrations/) so the tables match the models.

Runs at startup (main.py). On the command line the same is `alembic upgrade head` from backend/.
"""

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy.engine import make_url

from ..config import BACKEND_DIR
from .session import is_sqlite

log = logging.getLogger("lumen.db")


def alembic_config(url: str) -> Config:
    """backend/alembic.ini, pointed at `url` instead of DATABASE_URL."""
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))  # ini files treat % as a variable
    return cfg


def upgrade_to_latest(url: str) -> None:
    """Apply every migration the database at `url` does not have yet (a new SQLite file and its folder are created)."""
    sqlite_file = make_url(url).database if is_sqlite(url) else None
    if sqlite_file and sqlite_file != ":memory:":
        Path(sqlite_file).parent.mkdir(parents=True, exist_ok=True)
    command.upgrade(alembic_config(url), "head")
    log.info("database is at the latest migration")
