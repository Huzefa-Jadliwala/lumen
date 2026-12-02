"""Tokens and calls per request, including calls made in parallel threads (chunks, OCR pages)."""

from lumen.llm.usage import add_usage, track_usage
from lumen.pipeline.parallel import run_parallel


def test_counts_only_inside_a_tracked_request():
    add_usage(100, 100)  # no request is being tracked: ignored
    with track_usage() as usage:
        add_usage(10, 5)
        add_usage(2, 1)
    assert (usage.calls, usage.input_tokens, usage.output_tokens, usage.total_tokens) == (2, 12, 6, 18)


def test_parallel_calls_add_to_the_same_request():
    with track_usage() as usage:
        run_parallel(lambda _: add_usage(10, 1), range(20))
    assert (usage.calls, usage.total_tokens) == (20, 220)
