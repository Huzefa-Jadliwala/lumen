"""One log format for the whole backend (key=value pairs, easy to grep and to ship to a log service)."""

import logging


def setup_logging(level: str) -> None:
    """Log at `level` (LOG_LEVEL) to stderr: time, level, logger name, message."""
    logging.basicConfig(level=level.upper(), format="%(asctime)s %(levelname)s %(name)s %(message)s")
