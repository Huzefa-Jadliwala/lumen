"""Turn an uploaded PDF into clean text, page by page, and render pages as images for OCR.

A normal ("digital") PDF stores its characters in a text layer, which pypdf reads. A scanned PDF is only a photo
of each page: pypdf finds no text there. Those pages come back with empty text; the context service then sends
an image of the page to the model (pipeline/ocr.py) and puts the transcribed text in its place.
"""

import io
import re
import unicodedata

import pypdfium2
from pypdf import PdfReader

from ..config import settings
from ..core.errors import InvalidInputError, PayloadTooLargeError
from ..schemas import Page

PDF_MAGIC = b"%PDF"  # every PDF file starts with these bytes
BYTES_PER_MB = 1024 * 1024
# Page 1 at 0.7 x 72 dpi is about 400 px wide for A4: enough for the preview card in the UI.
THUMBNAIL_SCALE = 0.7


def extract_pages(data: bytes) -> list[Page]:
    """Validate the upload and return every page as cleaned text. Pages without a text layer have empty text."""
    if len(data) > settings.max_pdf_mb * BYTES_PER_MB:
        raise PayloadTooLargeError(f"PDF is larger than {settings.max_pdf_mb} MB")
    if not data.startswith(PDF_MAGIC):
        raise InvalidInputError("File is not a PDF")

    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception as exc:  # pypdf raises many different error types
        raise InvalidInputError(f"Could not read PDF: {exc}") from exc

    if len(reader.pages) > settings.max_pages_per_pdf:
        raise InvalidInputError(f"PDF has more than {settings.max_pages_per_pdf} pages")

    # Layout mode keeps sentences and table rows together (plain mode gave one word per line).
    return [
        Page(number=number, text=_clean(page.extract_text(extraction_mode="layout") or ""))
        for number, page in enumerate(reader.pages, start=1)
    ]


def has_text(page: Page) -> bool:
    """False for scanned pages (or near-empty ones, e.g. only a page number), which need OCR."""
    return len(page.text) >= settings.ocr_min_chars


def render_page_png(data: bytes, page_number: int, scale: float | None = None) -> bytes:
    """One page as a PNG image. The default scale (OCR_RENDER_SCALE) is for OCR: sharp enough for body text."""
    pdf = pypdfium2.PdfDocument(data)
    try:
        image = pdf[page_number - 1].render(scale=scale if scale is not None else settings.ocr_render_scale).to_pil()
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        return buf.getvalue()
    finally:
        pdf.close()


def render_thumbnail_png(data: bytes) -> bytes:
    """Page 1, small, for the preview card in the UI."""
    return render_page_png(data, 1, scale=THUMBNAIL_SCALE)


def _clean(text: str) -> str:
    """Plain text without PDF noise: unified characters, single spaces, at most one empty line in a row."""
    # NFKC turns ligatures (ﬁ, ﬃ) and non-breaking spaces into plain characters.
    text = unicodedata.normalize("NFKC", text).replace("\x00", "")
    text = "\n".join(re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines())
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
