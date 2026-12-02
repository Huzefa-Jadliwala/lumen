"""The hard rules on the fact checker's verdicts (pipeline/claims.py)."""

from lumen.pipeline.claims import article_sentences, final_verdicts, find_disputes
from lumen.schemas import Article, ClaimCheck, SentenceSource

ARTICLE = Article(
    headline="Faster customs for GlobalShip",
    lead="GlobalShip moves parcels in 200 countries. Integrating machine learning can streamline its customs checks.",
    body=["Acme AI builds document AI.", "It reads customs forms.", "Let's talk about it."],
    call_to_action="Talk to Acme AI today",
)
KNOWN = {"S1", "R1"}


def check(sentence: str, verdict: str, ids: list[str] | None = None) -> ClaimCheck:
    return ClaimCheck(field="?", sentence=sentence, verdict=verdict, evidence_fact_ids=ids or [], reason="model")


def test_sentences_are_split_per_field_in_reading_order():
    sentences = article_sentences(ARTICLE)
    assert [s.field for s in sentences] == ["headline", "lead", "lead", "body_1", "body_2", "body_3", "call_to_action"]
    assert sentences[2].text == "Integrating machine learning can streamline its customs checks."


def test_a_skipped_sentence_is_disputed_and_counts_as_unsupported_if_still_unrated():
    sentences = article_sentences(ARTICLE)
    checks = [check(s.text, "supported", ["S1"]) for s in sentences if s.field != "body_2"]
    disputes = find_disputes(sentences, checks, [])
    assert [d.sentence.text for d in disputes] == ["It reads customs forms."]

    final = final_verdicts(sentences, checks, rechecks=[], known_ids=KNOWN)
    assert len(final) == len(sentences)
    assert next(c for c in final if c.sentence == "It reads customs forms.").verdict == "unsupported"


def test_a_number_is_never_general_wording():
    sentences = article_sentences(ARTICLE)
    checks = [check(s.text, "no_factual_claim") for s in sentences]
    numbered = "GlobalShip moves parcels in 200 countries."
    assert numbered in [d.sentence.text for d in find_disputes(sentences, checks, [])]
    # The recheck still says "general wording": code decides it is a claim without a source.
    final = final_verdicts(sentences, checks, rechecks=[check(numbered, "no_factual_claim")], known_ids=KNOWN)
    assert next(c for c in final if c.sentence == numbered).verdict == "unsupported"


def test_a_digit_inside_a_name_is_not_a_number():
    sentences = article_sentences(ARTICLE.model_copy(update={"call_to_action": "Talk to ML6 today"}))
    checks = [check(s.text, "supported", ["S1"]) for s in sentences]
    checks[-1] = check("Talk to ML6 today", "no_factual_claim")
    assert find_disputes(sentences, checks, []) == []
    assert final_verdicts(sentences, checks, [], KNOWN)[-1].verdict == "no_factual_claim"


def test_writer_and_checker_must_agree_and_the_recheck_decides():
    sentences = article_sentences(ARTICLE)
    claim = "Integrating machine learning can streamline its customs checks."
    checks = [check(s.text, "no_factual_claim") for s in sentences]
    sources = [SentenceSource(field="lead", sentence=claim, fact_ids=["R1"])]  # the writer saw a claim here
    assert any(d.sentence.text == claim and "R1" in d.why for d in find_disputes(sentences, checks, sources))

    final = final_verdicts(sentences, checks, rechecks=[check(claim, "unsupported")], known_ids=KNOWN)
    assert next(c for c in final if c.sentence == claim).verdict == "unsupported"


def test_supported_needs_existing_fact_ids():
    sentences = article_sentences(ARTICLE)
    checks = [check(s.text, "supported", ["S1"]) for s in sentences]
    checks[0] = check(sentences[0].text, "supported", ["S99"])  # an invented id
    final = final_verdicts(sentences, checks, rechecks=[], known_ids=KNOWN)
    assert final[0].verdict == "unsupported" and "S99" in final[0].reason
    assert all(c.verdict == "supported" for c in final[1:])


def test_matching_ignores_punctuation_and_quotes():
    sentences = article_sentences(ARTICLE)
    checks = [check(s.text.rstrip(".") + " ", "supported", ["S1"]) for s in sentences]  # the model dropped the dots
    assert find_disputes(sentences, checks, []) == []
