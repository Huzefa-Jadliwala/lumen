"""Engine and sessions.

One session per HTTP request (api/deps.py: DbDep), committed when the request succeeds and rolled back when it
fails.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.engine.interfaces import DBAPIConnection
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import ConnectionPoolEntry

from ..config import settings


def is_sqlite(url: str) -> bool:
    """True for a SQLite DATABASE_URL (needs a few extra settings), False for Postgres."""
    return make_url(url).get_backend_name() == "sqlite"


def create_db_engine(url: str) -> Engine:
    """An engine for `url`. SQLite gets the settings it needs to behave like a server database."""
    if not is_sqlite(url):
        return create_engine(url, pool_pre_ping=True)

    # FastAPI runs sync routes in worker threads; SQLite connections may be shared between them.
    engine = create_engine(url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(connection: DBAPIConnection, _record: ConnectionPoolEntry) -> None:
        """Run on every new SQLite connection: turn on foreign keys and WAL mode."""
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")  # SQLite ignores foreign keys unless asked
        cursor.execute("PRAGMA journal_mode = WAL")  # readers do not wait for the writer
        cursor.close()

    return engine


class Database:
    """One database: its engine and a way to open sessions."""

    def __init__(self, url: str) -> None:
        self.url = url
        self.engine = create_db_engine(url)
        self._sessions = sessionmaker(self.engine, expire_on_commit=False)

    @contextmanager
    def session(self) -> Iterator[Session]:
        """A unit of work: commit on success, roll back on any error."""
        session = self._sessions()
        try:
            yield session
            session.commit()
        except BaseException:
            session.rollback()
            raise
        finally:
            session.close()


# The app's database. The engine connects lazily, on first use.
database = Database(settings.database_url)
