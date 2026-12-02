"""PDF in (text extraction, page images for OCR, chunking) and PDF out (newsletter rendering)."""

from .chunker import split_into_chunks
from .reader import extract_pages, has_text, render_page_png, render_thumbnail_png
from .renderer import render_article_pdf

__all__ = [
    "extract_pages",
    "has_text",
    "render_article_pdf",
    "render_page_png",
    "render_thumbnail_png",
    "split_into_chunks",
]
