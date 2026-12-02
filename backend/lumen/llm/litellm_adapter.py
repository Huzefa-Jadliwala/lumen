"""The LLM adapter: LiteLLM, one call style for 100+ providers (Gemini, OpenAI, Azure, Anthropic, Bedrock,
Vertex AI, Mistral, Ollama ...). The provider is part of the model name, so changing provider is a configuration change:

    LLM_MODEL=gemini/<model>                      Google AI Studio (native API)
    LLM_MODEL=vertex_ai/<model>                   Vertex AI (EU region, production)
    LLM_MODEL=azure/<deployment>                  Azure OpenAI
    LLM_MODEL=anthropic/<model> · ollama/<model>  ...

A model name without a provider prefix (e.g. gemini-4-hydrogen) is sent to LLM_BASE_URL as an
OpenAI-compatible model.
"""

import os
import re
import time
from typing import Any

# Use LiteLLM's bundled price/model list instead of downloading it at import time (no surprise network call).
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

import litellm  # noqa: E402 - must come after the environment setting above

from ..config import Settings, settings  # noqa: E402
from .base import (  # noqa: E402
    IMAGE_TEMPERATURE,
    STRUCTURED_TEMPERATURE,
    T,
    image_call_failed,
    image_messages,
    meter,
    no_parsable_output,
    text_messages,
)

litellm.telemetry = False
litellm.suppress_debug_info = True

# The default LLM_BASE_URL (Gemini's OpenAI-compatible endpoint): only meant for model names without a provider prefix.
DEFAULT_BASE_URL = Settings.model_fields["llm_base_url"].default
# Some models wrap their JSON in a ```json code block; this strips it.
_CODE_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$")


class LiteLLMClient:
    """The `LLM` interface on top of litellm.completion."""

    def __init__(self, *, api_key: str, model: str, base_url: str | None) -> None:
        self.api_key = api_key
        self.model, self.api_base = route(model, base_url)

    def structured(self, *, system: str, user: str, schema: type[T], step: str) -> T:
        """Ask the model for JSON that fits a Pydantic schema (facts, ideas, article, verdicts) and return it
        as that schema. Low temperature for stable answers; retries on overload; tokens and time are logged per step."""
        started = time.perf_counter()
        response = self._complete(
            messages=text_messages(system, user),
            response_format=schema,  # LiteLLM turns the Pydantic model into the provider's JSON-schema format
            temperature=STRUCTURED_TEMPERATURE,
            timeout=settings.llm_timeout_seconds,
            num_retries=settings.llm_max_retries,
        )
        meter(step=step, model=self.model, started=started, usage=response.usage)
        content = response.choices[0].message.content or ""
        try:
            return schema.model_validate_json(_CODE_FENCE.sub("", content.strip()))
        except ValueError as exc:
            raise no_parsable_output(step, content[:200]) from exc

    def read_image(self, *, prompt: str, image: bytes, media_type: str, step: str) -> str:
        """OCR: send one page image with the prompt and return the text the model reads from it. Fails fast:
        a page that times out becomes a ProviderError, so the caller reports it as unreadable instead of failing the upload."""
        started = time.perf_counter()
        try:
            response = self._complete(
                messages=image_messages(prompt, image, media_type),
                temperature=IMAGE_TEMPERATURE,
                timeout=settings.ocr_timeout_seconds,  # OCR fails fast (see settings)
                num_retries=settings.ocr_max_retries,
            )
        except (litellm.Timeout, litellm.APIConnectionError, litellm.InternalServerError, litellm.ServiceUnavailableError) as exc:
            raise image_call_failed(step, exc) from exc
        meter(step=step, model=self.model, started=started, usage=response.usage)
        return response.choices[0].message.content or ""

    def _complete(self, **kwargs: Any) -> litellm.ModelResponse:
        # drop_params: leave out settings a provider does not support (e.g. temperature on some Gemini models)
        # instead of failing; that is how one call style works across providers.
        """The one place that calls LiteLLM. The model name's prefix (gemini/, vertex_ai/, openai/ ...) picks
        the provider, so changing provider is a .env change."""
        return litellm.completion(model=self.model, api_key=self.api_key, api_base=self.api_base, drop_params=True, **kwargs)


def route(model: str, base_url: str | None) -> tuple[str, str | None]:
    """(LiteLLM model name, api_base). A provider prefix ("gemini/...") is used as is; a bare name goes to
    LLM_BASE_URL as an OpenAI-compatible model. The default Gemini base URL is only for bare names."""
    if "/" in model:
        return model, (base_url if base_url and base_url != DEFAULT_BASE_URL else None)
    return f"openai/{model}", base_url or DEFAULT_BASE_URL
