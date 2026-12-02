"""The LLM interface the pipeline depends on, plus what every adapter shares (token metering, message shapes).

The pipeline (facts, OCR, ideas, writer, fact checker) only knows `LLM`. The real one is LiteLLM
(litellm_adapter.py), where the provider is part of LLM_MODEL; tests plug in a fake one. Changing provider changes
no pipeline code.
"""

import base64
import logging
import time
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel

from ..core.errors import ProviderError
from .usage import add_usage

log = logging.getLogger("lumen.llm")
T = TypeVar("T", bound=BaseModel)

# Structured calls (facts, ideas, writing, fact check): a little freedom for natural wording.
STRUCTURED_TEMPERATURE = 0.3
# Image calls are transcription (OCR): no creativity.
IMAGE_TEMPERATURE = 0


class LLM(Protocol):
    def structured(self, *, system: str, user: str, schema: type[T], step: str) -> T:
        """One call that must return an instance of `schema`. `step` names the pipeline step for metering."""
        ...

    def read_image(self, *, prompt: str, image: bytes, media_type: str, step: str) -> str:
        """One call with an image (e.g. a scanned page) that returns plain text.
        Raises ProviderError when the call times out or the provider fails, so the caller can skip that image."""
        ...


def text_messages(system: str, user: str) -> list[dict[str, Any]]:
    """The chat messages of a structured call."""
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def image_messages(prompt: str, image: bytes, media_type: str) -> list[dict[str, Any]]:
    """The chat messages of an image call: the prompt plus the image as a base64 data URL."""
    data_url = f"data:{media_type};base64,{base64.b64encode(image).decode('ascii')}"
    content = [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": data_url}}]
    return [{"role": "user", "content": content}]


def no_parsable_output(step: str, detail: str | None) -> RuntimeError:
    """The error when the model's answer does not match the schema."""
    return RuntimeError(f"Model returned no parsable output in step '{step}': {detail}")


def image_call_failed(step: str, exc: Exception) -> ProviderError:
    """Log a failed image call and turn it into a ProviderError, so the caller can report that one page.
    Adapters only use this for timeouts and server errors: rate limits and bad keys affect every call and must stop
    the request."""
    log.warning("step=%s image call failed: %s", step, type(exc).__name__)
    return ProviderError(f"The model could not read the image ({type(exc).__name__}).")


def meter(*, step: str, model: str, started: float, usage: object) -> None:
    """Count the tokens of one call for the running request, and log it. Every adapter calls this after each call."""
    input_tokens = getattr(usage, "prompt_tokens", 0) or 0
    output_tokens = getattr(usage, "completion_tokens", 0) or 0
    add_usage(input_tokens, output_tokens)
    log.info(
        "step=%s model=%s seconds=%.1f input_tokens=%d output_tokens=%d",
        step,
        model,
        time.perf_counter() - started,
        input_tokens,
        output_tokens,
    )
