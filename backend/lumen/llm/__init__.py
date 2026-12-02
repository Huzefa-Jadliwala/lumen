"""Everything about talking to the model: one interface, the LiteLLM adapter, token counting.

base.py              the LLM interface the pipeline uses + shared token counting
client.py            creates the LiteLLM client from .env (get_llm / set_llm; tests plug in a fake)
litellm_adapter.py   LiteLLM: 100+ providers, chosen by model name
usage.py             tokens and calls per request (one PDF pair, one article)
"""

from .base import LLM
from .client import create_llm, get_llm, set_llm
from .usage import track_usage

__all__ = ["LLM", "create_llm", "get_llm", "set_llm", "track_usage"]
