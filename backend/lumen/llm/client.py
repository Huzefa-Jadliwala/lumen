"""Which model answers: LiteLLM, configured from .env, or a fake one plugged in by the tests.

LiteLLM speaks to 100+ providers; the provider is part of LLM_MODEL (gemini/..., vertex_ai/..., azure/...), so
changing provider is a .env change and the pipeline code stays the same.
"""

from ..config import settings
from ..core.errors import LLMNotConfiguredError
from .base import LLM

_llm: LLM | None = None


def create_llm() -> LLM:
    """The LiteLLM client, configured from LLM_MODEL, LLM_API_KEY and LLM_BASE_URL."""
    if not settings.llm_api_key:
        raise LLMNotConfiguredError("LLM_API_KEY is not set. Copy .env.example to .env and add a key.")
    # Imported only when used: LiteLLM is a large package.
    from .litellm_adapter import LiteLLMClient

    return LiteLLMClient(api_key=settings.llm_api_key, model=settings.llm_model, base_url=settings.llm_base_url)


def get_llm() -> LLM:
    """The configured model (created on first use)."""
    global _llm
    if _llm is None:
        _llm = create_llm()
    return _llm


def set_llm(llm: LLM | None) -> None:
    """Plug in another model, e.g. a fake one in tests. None resets to the configured model."""
    global _llm
    _llm = llm
