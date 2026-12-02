"""Database layer (SQLAlchemy 2 + Alembic).

base.py          declarative base for all tables
types.py         column types shared by the models (UTC datetimes)
session.py       engine and sessions from DATABASE_URL (SQLite now, Postgres later: only the URL changes)
migrate.py       applies the Alembic migrations (backend/migrations/) at startup
models/          one table per file: what is stored
repositories/    the only code that reads or writes tables; services call these, never SQL
"""

from .session import Database, database

__all__ = ["Database", "database"]
