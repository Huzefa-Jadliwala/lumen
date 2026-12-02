"""Alembic entry point: compares and migrates the database to lumen/db/models."""

from alembic import context
from sqlalchemy import engine_from_config, pool

from lumen.config import settings
from lumen.db import models  # noqa: F401 - registers every table on Base.metadata
from lumen.db.base import Base

config = context.config
# The app passes its URL (db/migrate.py); on the command line it comes from DATABASE_URL / .env.
url = config.get_main_option("sqlalchemy.url") or settings.database_url
target_metadata = Base.metadata


def run_offline() -> None:
    """`alembic upgrade head --sql`: print the SQL instead of running it."""
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_online() -> None:
    connectable = engine_from_config({"sqlalchemy.url": url}, prefix="sqlalchemy.", poolclass=pool.NullPool)
    with connectable.connect() as connection:
        # Batch mode lets SQLite alter tables (it copies the table); Postgres ignores it.
        context.configure(connection=connection, target_metadata=target_metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_offline()
else:
    run_online()
