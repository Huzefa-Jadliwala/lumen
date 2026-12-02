"""The main flow: PDFs -> context -> article -> PDF, plus error cases."""

from lumen.llm import set_llm

from .conftest import BAD_ARTICLE, GOOD_ARTICLE, FakeLLM, upload_pdfs


def test_full_flow(client, fake_llm):
    res = upload_pdfs(client)
    assert res.status_code == 201, res.text
    ctx = res.json()
    assert ctx["sender"]["facts"] == 1  # the fact with an invented quote was dropped
    assert ctx["usage"]["calls"] == 0  # FakeLLM does not go through the metered client

    detail = client.get(f"/api/contexts/{ctx['context_id']}").json()
    assert detail["sender_facts"]["company_name"] == "Acme AI"

    res = client.post("/api/articles", json={"context_id": ctx["context_id"], "prompt": "faster customs"})
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["report"]["passed"] is True
    assert set(body["article"]) == {"headline", "lead", "body", "call_to_action"}

    pdf = client.get(f"/api/articles/{body['article_id']}.pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")

    one = client.get(f"/api/articles/{body['article_id']}")
    assert one.status_code == 200 and one.json()["article"] == body["article"]
    history = client.get("/api/articles").json()
    assert [h["article_id"] for h in history] == [body["article_id"]]


def test_repair_loop_fixes_rules_and_claims(client):
    fake = FakeLLM([BAD_ARTICLE, GOOD_ARTICLE], unsupported_first=True)
    set_llm(fake)
    ctx = upload_pdfs(client).json()
    body = client.post("/api/articles", json={"context_id": ctx["context_id"], "prompt": "faster customs"}).json()
    assert body["report"]["rounds"] == 2
    assert body["report"]["passed"] is True
    assert "repair_1" in fake.calls


def test_unknown_ids_return_404(client, fake_llm):
    assert client.post("/api/articles", json={"context_id": "ctx_nope", "prompt": "anything"}).status_code == 404
    assert client.get("/api/contexts/ctx_nope").status_code == 404
    assert client.get("/api/articles/art_nope").status_code == 404
    assert client.get("/api/articles/art_nope.pdf").status_code == 404


def test_rejects_non_pdf(client, fake_llm):
    res = upload_pdfs(client, sender=b"hello")
    assert res.status_code == 422
    assert res.json()["detail"].startswith("sender PDF:")
    assert fake_llm.calls == []  # no tokens spent on a bad upload


def test_missing_api_key_returns_503(client, monkeypatch):
    from lumen.config import settings

    monkeypatch.setattr(settings, "llm_api_key", "")
    assert upload_pdfs(client).status_code == 503


def test_health_and_docs(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/openapi.json").status_code == 200


def test_one_upload_many_articles(client):
    """The PDFs are read once; every later article reuses the saved context (no second upload, no extra fact calls)."""
    fake = FakeLLM([GOOD_ARTICLE, GOOD_ARTICLE])
    set_llm(fake)
    ctx = upload_pdfs(client).json()

    for angle in ("faster customs", "fewer manual checks"):
        res = client.post("/api/articles", json={"context_id": ctx["context_id"], "prompt": angle})
        assert res.status_code == 201, res.text

    assert fake.calls.count("facts_sender") == 1  # the PDFs were not read again
    [saved] = client.get("/api/contexts").json()
    assert (saved["context_id"], saved["articles"]) == (ctx["context_id"], 2)
    assert {h["context_id"] for h in client.get("/api/articles").json()} == {ctx["context_id"]}
