"""Run several model calls at the same time (chunks of one PDF, OCR pages)."""

import contextvars
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor

from ..config import settings


def run_parallel[In, Out](fn: Callable[[In], Out], items: Sequence[In]) -> list[Out]:
    """`fn` for every item, at most LLM_CONCURRENCY at a time; results keep the order of `items`.

    Each task runs in a copy of the caller's context, so the per-request token totals (llm/usage.py) still
    see every call. Without the copy, calls made in worker threads would be missing from the request's token count.
    """
    if len(items) <= 1:
        return [fn(item) for item in items]
    with ThreadPoolExecutor(max_workers=settings.llm_concurrency) as pool:
        futures = [pool.submit(contextvars.copy_context().run, fn, item) for item in items]
        return [f.result() for f in futures]
