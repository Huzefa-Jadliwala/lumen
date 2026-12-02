"""The LiteLLM adapter behind the one `LLM` interface; the provider is chosen by LLM_MODEL.
LiteLLM's network call is replaced by a fake, so these tests need no key."""

from types import SimpleNamespace

import litellm
import pytest
from pydantic import BaseModel

from lumen.config import settings
from lumen.core.errors import ProviderError
from lumen.llm import create_llm, track_usage
from lumen.llm.litellm_adapter import DEFAULT_BASE_URL, LiteLLMClient, route


class Answer(BaseModel):
    city: str


def fake_response(content: str, prompt_tokens: int = 12, completion_tokens: int = 3):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
        usage=SimpleNamespace(prompt_tokens=prompt_tokens, completion_tokens=completion_tokens),
    )


@pytest.fixture
def calls(monkeypatch):
    """Records every litellm.completion call; answers with `calls.answer`."""
    recorded = SimpleNamespace(kwargs=[], answer=fake_response('{"city": "Ghent"}'))

    def completion(**kwargs):
        recorded.kwargs.append(kwargs)
        if isinstance(recorded.answer, Exception):
            raise recorded.answer
        return recorded.answer

    monkeypatch.setattr(litellm, "completion", completion)
    return recorded


# --- which provider ---


def test_create_llm_gives_the_litellm_client(monkeypatch):
    monkeypatch.setattr(settings, "llm_api_key", "test-key")
    assert isinstance(create_llm(), LiteLLMClient)


def test_provider_prefix_routes_natively_and_bare_names_stay_openai_compatible():
    # Provider in the model name: LiteLLM talks to that provider's own API.
    assert route("gemini/gemini-3.5-flash-lite", DEFAULT_BASE_URL) == ("gemini/gemini-3.5-flash-lite", None)
    assert route("azure/my-deployment", "https://example.openai.azure.com") == (
        "azure/my-deployment",
        "https://example.openai.azure.com",
    )
    # No prefix (today's .env): an OpenAI-compatible model at LLM_BASE_URL, exactly as before.
    assert route("gemini-3.5-flash-lite", DEFAULT_BASE_URL) == ("openai/gemini-3.5-flash-lite", DEFAULT_BASE_URL)


# --- calls ---


def test_structured_call_parses_json_and_meters_tokens(calls):
    client = LiteLLMClient(api_key="k", model="gemini/gemini-3.5-flash-lite", base_url=None)
    calls.answer = fake_response('```json\n{"city": "Ghent"}\n```')  # some models wrap JSON in a code block

    with track_usage() as usage:
        assert client.structured(system="s", user="u", schema=Answer, step="facts_sender") == Answer(city="Ghent")
    sent = calls.kwargs[0]
    assert sent["model"] == "gemini/gemini-3.5-flash-lite" and sent["response_format"] is Answer
    assert sent["num_retries"] == settings.llm_max_retries
    assert sent["drop_params"] is True  # settings a provider does not support are left out, not an error
    assert (usage.calls, usage.total_tokens) == (1, 15)  # 12 in + 3 out, counted like every other call


def test_image_call_sends_a_data_url_and_uses_the_ocr_timeout(calls):
    client = LiteLLMClient(api_key="k", model="gemini/x", base_url=None)
    calls.answer = fake_response("Page text")

    assert client.read_image(prompt="read", image=b"\x89PNG", media_type="image/png", step="ocr_receiver") == "Page text"
    sent = calls.kwargs[0]
    assert sent["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,")
    assert (sent["timeout"], sent["num_retries"]) == (settings.ocr_timeout_seconds, settings.ocr_max_retries)


def test_image_timeout_becomes_provider_error_so_the_page_is_reported(calls):
    client = LiteLLMClient(api_key="k", model="gemini/x", base_url=None)
    calls.answer = litellm.Timeout(message="slow", model="gemini/x", llm_provider="gemini")
    with pytest.raises(ProviderError):
        client.read_image(prompt="read", image=b"\x89PNG", media_type="image/png", step="ocr_receiver")


def test_unparsable_answer_is_a_clear_error(calls):
    client = LiteLLMClient(api_key="k", model="gemini/x", base_url=None)
    calls.answer = fake_response("sorry, no JSON")
    with pytest.raises(RuntimeError, match="no parsable output in step 'write'"):
        client.structured(system="s", user="u", schema=Answer, step="write")
