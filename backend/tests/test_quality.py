"""Pure functions: template rules and quote matching."""

from lumen.pipeline.prompts import length_guidance
from lumen.pipeline.quality import check_template, count_words, measure, quote_in_source
from lumen.schemas import TEMPLATE

from .conftest import BAD_ARTICLE, GOOD_ARTICLE, SENDER_TEXT, words


def test_count_words():
    assert count_words("Document AI cuts customs delays.") == 5
    assert count_words("state-of-the-art, it's fine") == 3


def test_template_rules():
    assert all(c.ok for c in check_template(GOOD_ARTICLE))
    failed = [c.rule for c in check_template(BAD_ARTICLE) if not c.ok]
    assert "body: exactly 3 paragraphs" in failed


def test_quote_matching_survives_ligatures():
    assert quote_in_source("offices in Berlin", "oﬃces in Berlin")


def test_quote_matching_survives_pdf_line_breaks():
    assert quote_in_source("customs forms", "reads cus-\ntoms   forms in seconds")
    assert not quote_in_source("won the Nobel prize", SENDER_TEXT)


def test_measure_counts_each_paragraph():
    lengths = measure(GOOD_ARTICLE.model_copy(update={"body": [words(50), words(60), words(61)]}))
    assert lengths.paragraphs == [50, 60, 61] and lengths.body == 171 and lengths.lead == 40


def test_short_body_gets_concrete_repair_guidance():
    short = measure(GOOD_ARTICLE.model_copy(update={"body": [words(50), words(60), words(61)]}))
    guidance = "\n".join(length_guidance(short, ["R2", "S3"]))
    assert "171 words (paragraphs: 50 / 60 / 61)" in guidance
    assert f"Add about {TEMPLATE.body_target - 171} words" in guidance
    assert "R2, S3" in guidance  # unused facts offered as material, so it grows with substance


def test_long_body_is_told_to_cut_and_good_article_gets_no_guidance():
    long = measure(GOOD_ARTICLE.model_copy(update={"body": [words(100)] * 3}))
    assert "Cut about 85 words" in "\n".join(length_guidance(long, ["R2"]))
    assert length_guidance(measure(GOOD_ARTICLE), ["R2"]) == []
