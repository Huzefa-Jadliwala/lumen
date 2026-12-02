"""The sample PDF pair behind "Try with sample PDFs"."""

from lumen.config import settings

from .conftest import make_pdf


def test_sample_pdfs_are_served(client, tmp_path, monkeypatch):
    sender = tmp_path / "sender-acme.pdf"
    sender.write_bytes(make_pdf("Acme AI builds document AI."))
    monkeypatch.setattr(settings, "sample_sender_pdf", sender)

    res = client.get("/api/samples/sender")
    assert res.status_code == 200 and res.content.startswith(b"%PDF")
    assert 'filename="sender-acme.pdf"' in res.headers["content-disposition"]


def test_missing_sample_and_unknown_role(client, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "sample_receiver_pdf", tmp_path / "nope.pdf")
    assert client.get("/api/samples/receiver").status_code == 404
    assert client.get("/api/samples/other").status_code == 422
