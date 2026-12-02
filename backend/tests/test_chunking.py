"""Long PDFs: page-aligned chunks with overlap, facts per chunk, merged without duplicates."""

import re

from lumen.config import settings
from lumen.documents import split_into_chunks
from lumen.llm import set_llm
from lumen.pipeline.merge import merge_fact_sheets
from lumen.schemas import Fact, FactSheet, Page

from .conftest import GOOD_ARTICLE, FakeLLM, make_multipage_pdf, make_pdf, upload_pdfs


def pages(n: int, chars: int = 400) -> list[Page]:
    return [Page(number=i, text="x" * chars) for i in range(1, n + 1)]


# --- chunker ---


def test_short_document_is_one_chunk():
    chunks = split_into_chunks(pages(3), max_tokens=10_000)
    assert len(chunks) == 1 and [p.number for p in chunks[0].pages] == [1, 2, 3]


def test_long_document_is_split_on_pages_with_one_page_overlap():
    # each page is about 100 tokens, so 3 pages fit in 320
    chunks = split_into_chunks(pages(10), max_tokens=320, overlap_pages=1)
    numbers = [[p.number for p in c.pages] for c in chunks]
    assert numbers[0] == [1, 2, 3]
    assert numbers[1][0] == 3  # the last page of a chunk is the first page of the next one
    assert {n for c in numbers for n in c} == set(range(1, 11))  # no page is lost
    assert numbers[-1][-1] == 10


def test_a_page_bigger_than_the_limit_is_its_own_chunk():
    big = [Page(number=1, text="a" * 100), Page(number=2, text="b" * 10_000), Page(number=3, text="c" * 100)]
    chunks = split_into_chunks(big, max_tokens=500, overlap_pages=0)
    assert [[p.number for p in c.pages] for c in chunks] == [[1], [2], [3]]


# --- merge ---


def test_merge_removes_duplicates_and_numbers_again():
    a = FactSheet(
        company_name="Acme AI",
        facts=[
            Fact(id="S1", statement="Acme has 140 experts.", quote="140 experts", page=1),
            Fact(id="S2", statement="Acme is in Ghent.", quote="based in Ghent", page=2),
        ],
    )
    b = FactSheet(
        company_name="",  # this chunk did not see the name
        facts=[
            Fact(id="S1", statement="Acme is located in Ghent.", quote="Based  in Ghent", page=2),  # same quote (overlap page)
            Fact(id="S2", statement="acme has 140 experts", quote="a team of 140 experts", page=5),  # same statement
            Fact(id="S3", statement="Acme was founded in 2013.", quote="founded in 2013", page=6),
        ],
    )
    merged = merge_fact_sheets([a, b], "S")
    assert merged.company_name == "Acme AI"
    # Of two duplicates the one with the longer quote stays, in the place of the first.
    assert [(f.id, f.quote) for f in merged.facts] == [
        ("S1", "a team of 140 experts"),
        ("S2", "based in Ghent"),
        ("S3", "founded in 2013"),
    ]


def sheet(*facts: tuple[str, str, int]) -> FactSheet:
    return FactSheet(
        company_name="Acme AI", facts=[Fact(id=f"S{i}", statement=s, quote=q, page=p) for i, (s, q, p) in enumerate(facts, 1)]
    )


def test_merge_joins_a_partial_quote_of_the_overlap_page_and_keeps_the_longer_one():
    chunk1 = sheet(("Acme employs 140 specialists.", "Acme has 140 experts in Ghent and Brussels.", 2))
    chunk2 = sheet(("Acme has 140 experts.", "Acme has 140 experts in Ghent", 2))  # other words, part of the quote
    merged = merge_fact_sheets([chunk1, chunk2], "S")
    assert [f.quote for f in merged.facts] == ["Acme has 140 experts in Ghent and Brussels."]


def test_merge_never_joins_different_numbers():
    merged = merge_fact_sheets(
        [
            sheet(("Acme has 140 experts.", "Acme has 140 experts in Ghent", 2)),
            sheet(("Acme has 14 experts.", "Acme has 14 experts in Ghent", 2)),  # one character apart
            sheet(("Acme has 140 experts in Ghent.", "140 experts in Ghent", 3)),
            # "140 experts in Ghent" is inside "1140 experts in Ghent" as text, but not as whole words
            sheet(("Acme has 1140 experts.", "Acme has 1140 experts in Ghent", 4)),
        ],
        "S",
    )
    assert [f.quote for f in merged.facts] == [
        "Acme has 140 experts in Ghent",  # the third sheet's quote is part of it: same fact
        "Acme has 14 experts in Ghent",
        "Acme has 1140 experts in Ghent",
    ]


def test_merge_ignores_very_short_contained_quotes():
    merged = merge_fact_sheets(
        [
            sheet(("Acme is in Ghent.", "in Ghent", 1)),  # 2 words: too short to count as "contained"
            sheet(("Acme opened an office in Ghent.", "Acme opened an office in Ghent", 4)),
        ],
        "S",
    )
    assert len(merged.facts) == 2


# --- whole flow ---


class OneFactPerPageLLM(FakeLLM):
    """Returns one fact per "[page N]" block it is shown, quoting that page's first line."""

    def structured(self, *, system, user, schema, step):
        if schema is not FactSheet:
            return super().structured(system=system, user=user, schema=schema, step=step)
        self.calls.append(step)
        prefix = re.search(r"Give fact ids (\w)1", user).group(1)
        blocks = re.findall(r"\[page (\d+)\]\n([^\n]+)", user)
        facts = [Fact(id=f"{prefix}{i}", statement=line, quote=line, page=int(n)) for i, (n, line) in enumerate(blocks, 1)]
        return FactSheet(company_name="Acme AI" if prefix == "S" else "GlobalShip", facts=facts)


def test_forty_page_pdf_is_read_in_chunks(client, monkeypatch):
    monkeypatch.setattr(settings, "chunk_max_tokens", 100)  # about 5 of these short pages per chunk
    fake = OneFactPerPageLLM([GOOD_ARTICLE])
    set_llm(fake)
    long_pdf = make_multipage_pdf([f"Acme AI shipped project {n} in the year {2000 + n}" for n in range(1, 41)])

    res = upload_pdfs(client, sender=long_pdf, receiver=make_pdf("GlobalShip moves parcels in 200 countries"))
    assert res.status_code == 201, res.text
    sender = res.json()["sender"]

    chunk_calls = [c for c in fake.calls if c.startswith("facts_sender_chunk")]
    assert sender["chunks"] > 1 and len(chunk_calls) == sender["chunks"]
    assert sender["facts"] == 40  # one per page: the overlap pages were seen twice but kept once
    assert res.json()["receiver"]["chunks"] == 1  # a short PDF is still one call

    detail = client.get(f"/api/contexts/{res.json()['context_id']}").json()
    assert [f["id"] for f in detail["sender_facts"]["facts"]] == [f"S{i}" for i in range(1, 41)]
    assert sorted(f["page"] for f in detail["sender_facts"]["facts"]) == list(range(1, 41))
