"""Scanned PDFs: pages without a text layer are rendered and transcribed, then go through the normal fact flow."""

import io

from pypdf import PdfReader, PdfWriter

from lumen.config import settings
from lumen.core.errors import ProviderError
from lumen.documents import extract_pages, has_text
from lumen.llm import set_llm

from .conftest import GOOD_ARTICLE, FakeLLM, make_pdf, make_scanned_pdf, upload_pdfs

SCAN = make_scanned_pdf("GlobalShip moves parcels in 200 countries. Customs checks slow down GlobalShip.")


def test_a_scan_has_no_text_layer():
    [page] = extract_pages(SCAN)
    assert not has_text(page)
    [page] = extract_pages(make_pdf("GlobalShip moves parcels in 200 countries"))
    assert has_text(page)


def test_scanned_receiver_is_read_by_ocr(client, fake_llm):
    res = upload_pdfs(client, receiver=SCAN)
    assert res.status_code == 201, res.text
    receiver = res.json()["receiver"]
    assert receiver["ocr_pages"] == 1
    assert receiver["facts"] == 1  # the quote is checked against the OCR text, so the fact survives
    assert fake_llm.calls.count("ocr_receiver") == 1
    assert "ocr_sender" not in fake_llm.calls  # the sender has a text layer: no OCR call
    assert receiver["ocr_page_numbers"] == [1] and res.json()["sender"]["ocr_page_numbers"] == []
    # The saved pair says the same after a reload (the workspace flags facts from OCR pages).
    saved = client.get(f"/api/contexts/{res.json()['context_id']}").json()
    assert saved["receiver"]["ocr_page_numbers"] == [1]


def test_scan_without_ocr_fails_before_any_model_call(client, fake_llm, monkeypatch):
    monkeypatch.setattr(settings, "ocr_enabled", False)
    res = upload_pdfs(client, receiver=SCAN)
    assert res.status_code == 422
    assert "OCR is switched off" in res.json()["detail"]
    assert fake_llm.calls == []


def test_too_many_scanned_pages_fail_before_any_model_call(client, fake_llm, monkeypatch):
    monkeypatch.setattr(settings, "max_ocr_pages", 0)
    res = upload_pdfs(client, receiver=SCAN)
    assert res.status_code == 422
    assert "OCR reads at most 0 pages" in res.json()["detail"]
    assert fake_llm.calls == []


class FailsOnSecondPage(FakeLLM):
    """Reads the first scanned page, times out on the second (as gemini-3.5-flash-lite did on a dense page)."""

    def read_image(self, *, prompt, image, media_type, step):
        self.calls.append(step)
        if self.calls.count(step) == 2:
            raise ProviderError("timeout")
        return self.ocr_text


def two_page_scan() -> bytes:
    writer = PdfWriter()
    for _ in range(2):
        writer.add_page(PdfReader(io.BytesIO(SCAN)).pages[0])
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def test_a_page_the_model_cannot_read_is_reported_not_hidden(client, monkeypatch):
    monkeypatch.setattr(settings, "llm_concurrency", 1)  # one page after the other, so "second" is page 2
    set_llm(FailsOnSecondPage([GOOD_ARTICLE]))

    res = upload_pdfs(client, receiver=two_page_scan())
    assert res.status_code == 201, res.text
    receiver = res.json()["receiver"]
    assert receiver["unreadable_pages"] == [2]
    assert (receiver["ocr_pages"], receiver["facts"]) == (1, 1)  # page 1 still worked
