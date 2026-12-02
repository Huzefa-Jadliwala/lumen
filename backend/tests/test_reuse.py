"""The same PDF file uploaded again (same bytes, same role) is not read again: same facts, no tokens."""

from .conftest import RECEIVER_TEXT, SENDER_TEXT, make_pdf, upload_pdfs


def test_the_same_two_pdfs_again_open_the_saved_pair_without_any_model_call(client, fake_llm):
    sender, receiver = make_pdf(SENDER_TEXT), make_pdf(RECEIVER_TEXT)
    first = upload_pdfs(client, sender, receiver).json()
    calls = len(fake_llm.calls)

    again = upload_pdfs(client, sender, receiver).json()

    assert again["context_id"] == first["context_id"]
    assert len(fake_llm.calls) == calls and again["usage"]["calls"] == 0
    assert len(client.get("/api/contexts").json()) == 1


def test_a_known_sender_is_reused_and_only_the_new_receiver_is_read(client, fake_llm):
    sender = make_pdf(SENDER_TEXT)
    first = upload_pdfs(client, sender, make_pdf(RECEIVER_TEXT)).json()
    fake_llm.calls.clear()

    second = upload_pdfs(client, sender, make_pdf(RECEIVER_TEXT + " GlobalShip opened a hub in Ghent.")).json()

    assert second["context_id"] != first["context_id"]
    assert second["sender"]["document_id"] == first["sender"]["document_id"]
    assert second["sender"]["facts"] == first["sender"]["facts"]
    assert second["receiver"]["document_id"] != first["receiver"]["document_id"]
    assert "facts_sender" not in fake_llm.calls and "facts_receiver" in fake_llm.calls


def test_the_same_file_in_the_other_role_is_read_again(client, fake_llm):
    both = make_pdf(f"{SENDER_TEXT} {RECEIVER_TEXT}")
    first = upload_pdfs(client, both, make_pdf(RECEIVER_TEXT)).json()
    fake_llm.calls.clear()

    second = upload_pdfs(client, make_pdf(SENDER_TEXT), both).json()  # the same file, now as the receiver

    assert second["receiver"]["document_id"] != first["sender"]["document_id"]
    assert "facts_receiver" in fake_llm.calls
