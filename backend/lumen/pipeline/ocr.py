"""OCR for scanned pages: the model reads an image of the page and returns its text.

Why OCR to text first, instead of letting the model take facts straight from the image: our main guard against
invented facts is that code checks every fact's quote against the document text. With OCR text, that check
still works for scanned pages. Straight from the image, there would be no text to check against.

The POC uses the same configured model and key (it reads images). In production a dedicated OCR service
(Google Document AI, AWS Textract, Azure Document Intelligence) is stronger on tables and forms.
"""

import logging

from ..core.errors import ProviderError
from ..llm import LLM
from ..schemas import Role
from . import prompts
from .parallel import run_parallel

log = logging.getLogger("lumen.pipeline")


def transcribe_pages(llm: LLM, role: Role, images: dict[int, bytes]) -> dict[int, str]:
    """Page number -> PNG in, page number -> text out ("" when the page could not be read). Pages run in parallel.

    One failed page does not stop the document: it comes back empty, and the context service reports it as
    unreadable, so the user sees which page is missing instead of losing it silently.
    """
    numbers = sorted(images)

    def read(n: int) -> str:
        """Transcribe one page image. A failed page returns "" and is later reported as unreadable."""
        try:
            return llm.read_image(prompt=prompts.OCR_PROMPT, image=images[n], media_type="image/png", step=f"ocr_{role}").strip()
        except ProviderError:
            return ""

    texts = run_parallel(read, numbers)
    log.info("role=%s ocr_pages=%s unreadable=%s", role, numbers, [n for n, t in zip(numbers, texts, strict=True) if not t])
    return dict(zip(numbers, texts, strict=True))
