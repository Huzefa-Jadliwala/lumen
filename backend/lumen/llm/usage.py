"""Tokens and model calls per request: how much model work one PDF pair, one article or one idea batch took.

`track_usage()` opens a counter for one request; every adapter call adds to it through `add_usage()`. The counter
lives in a context variable, so parallel chunk and OCR calls (pipeline/parallel.py copies the context into each
thread) add to the same request; a lock keeps those additions safe.
"""

import threading
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from ..schemas import TokenTotals

_current: ContextVar[TokenTotals | None] = ContextVar("current_usage", default=None)
_lock = threading.Lock()


@contextmanager
def track_usage() -> Iterator[TokenTotals]:
    """Count the tokens and calls of every model call made inside the block (one context, one article)."""
    totals = TokenTotals()
    token = _current.set(totals)
    try:
        yield totals
    finally:
        _current.reset(token)


def add_usage(input_tokens: int, output_tokens: int) -> None:
    """Called by the adapters after each model call. Outside `track_usage()` it does nothing."""
    totals = _current.get()
    if totals is None:
        return
    with _lock:
        totals.calls += 1
        totals.input_tokens += input_tokens
        totals.output_tokens += output_tokens
