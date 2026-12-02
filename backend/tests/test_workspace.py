"""The workspace screen: stored original PDFs, thumbnails, and grounded article ideas."""

from lumen.db.models import DocumentModel
from lumen.db.repositories import ContextRepository

from .conftest import upload_pdfs


def test_upload_keeps_the_files_and_suggests_grounded_ideas(client, fake_llm):
    ctx = upload_pdfs(client).json()
    sender = ctx["sender"]
    assert sender["has_file"] and sender["document_id"].startswith("doc_")

    pdf = client.get(f"/api/documents/{sender['document_id']}/file")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert pdf.headers["content-type"] == "application/pdf"
    thumb = client.get(f"/api/documents/{sender['document_id']}/thumbnail")
    assert thumb.status_code == 200 and thumb.content.startswith(b"\x89PNG")

    detail = client.get(f"/api/contexts/{ctx['context_id']}").json()
    # Of three suggestions, only the one citing existing sender AND receiver facts is kept.
    assert [i["title"] for i in detail["ideas"]] == ["Faster customs, idea 1"]
    assert detail["ideas"][0]["fact_ids"] == ["S1", "R1"]
    assert detail["sender_facts"]["company_name"] == "Acme AI" and detail["articles"] == 0


def test_more_ideas_are_added_after_the_first_ones(client, fake_llm):
    ctx = upload_pdfs(client).json()
    res = client.post(f"/api/contexts/{ctx['context_id']}/ideas")
    assert res.status_code == 200, res.text
    assert [i["title"] for i in res.json()["ideas"]] == ["Faster customs, idea 1", "Faster customs, idea 2"]
    assert fake_llm.calls.count("ideas") == 2


def test_unknown_documents_and_documents_without_a_file_answer_404(client, fake_llm, test_db):
    assert client.get("/api/documents/doc_unknown/file").status_code == 404
    ctx = upload_pdfs(client).json()
    doc_id = ctx["receiver"]["document_id"]
    # A document saved before files were kept has no file key.
    with test_db.session() as db:
        db.get(DocumentModel, doc_id).file_key = None
    assert client.get(f"/api/documents/{doc_id}/file").status_code == 404
    with test_db.session() as db:
        assert ContextRepository(db).get_document(doc_id).file_key is None


def test_failed_ideas_do_not_lose_the_upload(client, fake_llm):
    def broken(*, system, user, schema, step):
        if step == "ideas":
            raise RuntimeError("provider down")
        return type(fake_llm).structured(fake_llm, system=system, user=user, schema=schema, step=step)

    fake_llm.structured = broken
    res = upload_pdfs(client)
    assert res.status_code == 201, res.text
    detail = client.get(f"/api/contexts/{res.json()['context_id']}").json()
    assert detail["ideas"] == [] and detail["sender"]["facts"] == 1  # facts saved; the UI offers "Get ideas"
