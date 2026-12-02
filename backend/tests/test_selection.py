"""Long fact lists: one call picks the facts for the angle before writing; short lists are sent whole."""

import pytest

from lumen.config import settings
from lumen.pipeline.selection import select_facts
from lumen.pipeline.writer import generate_article
from lumen.schemas import Context, Fact, FactPick, FactSheet, Page, SourceDocument

from .conftest import GOOD_ARTICLE, FakeLLM


def context(senders: int, receivers: int) -> Context:
    def sheet(prefix: str, n: int, name: str) -> FactSheet:
        return FactSheet(
            company_name=name,
            facts=[Fact(id=f"{prefix}{i}", statement=f"{name} fact {i}", quote=f"quote {i}", page=1) for i in range(1, n + 1)],
        )

    def doc(role: str) -> SourceDocument:
        return SourceDocument(role=role, filename=f"{role}.pdf", pages=[Page(number=1, text="text")])

    return Context(
        context_id="ctx_test",
        sender=doc("sender"),
        receiver=doc("receiver"),
        sender_facts=sheet("S", senders, "Acme AI"),
        receiver_facts=sheet("R", receivers, "GlobalShip"),
    )


class PickingLLM(FakeLLM):
    """Picks the given ids (or fails), and records what the writer was shown."""

    def __init__(self, pick: list[str] | Exception, **kwargs) -> None:
        super().__init__(**kwargs)
        self.pick = pick
        self.writer_input = ""

    def structured(self, *, system, user, schema, step):
        if schema is FactPick:
            self.calls.append(step)
            if isinstance(self.pick, Exception):
                raise self.pick
            return FactPick(fact_ids=self.pick)
        if step == "write":
            self.writer_input = user
        return super().structured(system=system, user=user, schema=schema, step=step)


@pytest.fixture(autouse=True)
def small_limits(monkeypatch):
    """Selection from 10 facts on, at least 2 per company."""
    monkeypatch.setattr(settings, "select_facts_above", 10)
    monkeypatch.setattr(settings, "selected_facts_target", 4)
    monkeypatch.setattr(settings, "selected_facts_min_per_company", 2)


def test_a_short_list_is_sent_whole_without_a_call():
    llm = PickingLLM(pick=["S1"])
    ctx = context(senders=5, receivers=5)  # 10 facts: not above the limit
    selected, selection = select_facts(llm, ctx, "customs")
    assert selected is ctx and selection is None
    assert llm.calls == []


def test_a_long_list_keeps_only_the_picked_facts_with_their_ids():
    llm = PickingLLM(pick=["R7", " S2", "S10", "R1", "R99"])  # R99 does not exist: ignored
    selected, selection = select_facts(llm, context(senders=10, receivers=10), "customs")
    assert llm.calls == ["select_facts"]
    assert [f.id for f in selected.sender_facts.facts] == ["S2", "S10"]
    assert [f.id for f in selected.receiver_facts.facts] == ["R1", "R7"]
    assert selection is not None
    assert selection.fact_ids == ["S2", "S10", "R1", "R7"] and selection.total == 20


def test_a_pick_with_too_few_facts_of_one_company_falls_back_to_all_facts():
    ctx = context(senders=10, receivers=10)
    selected, selection = select_facts(PickingLLM(pick=["S1", "S2", "S3", "R1"]), ctx, "customs")  # only 1 receiver fact
    assert selected is ctx and selection is None


def test_a_failed_selection_call_falls_back_to_all_facts():
    ctx = context(senders=10, receivers=10)
    selected, selection = select_facts(PickingLLM(pick=RuntimeError("provider down")), ctx, "customs")
    assert selected is ctx and selection is None


def test_the_writer_sees_only_the_selected_facts_and_the_report_says_so():
    llm = PickingLLM(pick=["S1", "S2", "R1", "R2"], drafts=[GOOD_ARTICLE])
    _, report = generate_article(llm, context(senders=10, receivers=10), "customs")
    assert llm.calls[:2] == ["select_facts", "write"]
    assert "S1: Acme AI fact 1" in llm.writer_input and "R2: GlobalShip fact 2" in llm.writer_input
    assert "S3:" not in llm.writer_input and "R10:" not in llm.writer_input
    assert report.fact_selection is not None and report.fact_selection.total == 20
