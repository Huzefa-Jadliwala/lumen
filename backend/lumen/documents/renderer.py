"""Render an article as a PDF in two parts: the newsletter for the client, then the fact check for the editor.

Page 1 is client-ready: only the sender's brand band and the article, nothing internal, so it can be sent as is.
From page 2 the fact check follows under its own "FACT CHECK" band: the verdict, then every factual sentence with
the facts, exact quotes, files and pages behind it (an audit trail). An article that did not pass the checks gets a
diagonal "DRAFT - NEEDS EDITOR REVIEW" watermark on every page, including page 1, so it cannot be sent by mistake.
Fonts are the PDF built-ins (Helvetica): nothing to bundle. They have no tick or cross glyphs, so those are drawn.
"""

import io
from dataclasses import dataclass
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Flowable, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..schemas import ArticleResponse, ClaimCheck, Context, Fact

# --- Theme ------------------------------------------------------------------------------

BRAND = colors.HexColor("#ea5a2b")  # ML6 orange, as in the app
INK = colors.HexColor("#1c1c1c")
INK_SOFT = colors.HexColor("#3a3a3a")  # the lead
INK_FACT = colors.HexColor("#333333")  # fact lines on the fact-check pages
MUTED = colors.HexColor("#6b6b6b")
LINE = colors.HexColor("#e4e4e4")
OK = colors.HexColor("#1f8a5b")
BAD = colors.HexColor("#c2410c")
OK_SOFT = colors.HexColor("#e6f4ec")
BAD_SOFT = colors.HexColor("#fbe9e2")

PAGE_W, PAGE_H = A4
MARGIN_X = 22 * mm
BAND_H = 15 * mm
FOOTER_H = 14 * mm
DATE_FORMAT = "%d %b %Y"  # 27 Nov 2026


def _hex(color: colors.Color) -> str:
    """The colour as "#rrggbb", for <font color> inside a Paragraph."""
    return "#" + color.hexval()[2:]


def _factual_claims(article: ArticleResponse) -> list[ClaimCheck]:
    """The fact checks of sentences that state a fact (invitations and questions left out)."""
    return [c for c in article.report.fact_checks if c.verdict != "no_factual_claim"]


def _styles() -> dict[str, ParagraphStyle]:
    """The fonts, sizes and colours of every text block in the PDF, in one place."""
    base = ParagraphStyle("base", fontName="Helvetica", fontSize=11, leading=17, textColor=INK)
    return {
        "headline": ParagraphStyle("headline", base, fontName="Helvetica-Bold", fontSize=27, leading=32, spaceAfter=14),
        "lead": ParagraphStyle("lead", base, fontSize=13, leading=19.5, textColor=INK_SOFT),
        "body": ParagraphStyle("body", base, spaceAfter=10),
        "cta": ParagraphStyle("cta", base, fontName="Helvetica-Bold", fontSize=13, leading=17, textColor=colors.white),
        "h2": ParagraphStyle("h2", base, fontName="Helvetica-Bold", fontSize=17, leading=22, spaceAfter=4),
        "intro": ParagraphStyle("intro", base, fontSize=9.5, leading=14, textColor=MUTED, spaceAfter=10),
        "sentence": ParagraphStyle("sentence", base, fontName="Helvetica-Oblique", fontSize=10.5, leading=15),
        "fact": ParagraphStyle("fact", base, fontSize=9, leading=13, leftIndent=10, textColor=INK_FACT),
        "flag": ParagraphStyle("flag", base, fontName="Helvetica-Bold", fontSize=8.5, leading=12, leftIndent=10),
        "verdict": ParagraphStyle("verdict", base, fontSize=9.5, leading=15),
    }


# --- Public -----------------------------------------------------------------------------


def render_article_pdf(article: ArticleResponse, context: Context | None = None) -> bytes:
    """The newsletter PDF. `context` (the PDF pair) adds the quotes to the sources page; without it, ids only."""
    pages = _Pages.of(article)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=BAND_H + 14 * mm,
        bottomMargin=FOOTER_H + 8 * mm,
        title=article.article.headline,
        author=article.sender_company,
        subject=f"Newsletter for {article.receiver_company}",
        creator="Lumen",
    )
    styles = _styles()
    story = _newsletter(article, styles, doc.width) + [PageBreak()] + _fact_check(article, context, styles, doc.width)
    # The article fits one page (the template limits its length), so page 1 = newsletter, the rest = fact check.
    doc.build(story, onFirstPage=pages.newsletter, onLaterPages=pages.fact_check)
    return buf.getvalue()


# --- Page 1: the newsletter --------------------------------------------------------------


def _newsletter(article: ArticleResponse, s: dict[str, ParagraphStyle], width: float) -> list[Flowable]:
    """Page 1, the part for the client: headline, lead, the 3 body paragraphs and the call to action.
    Nothing internal (no fact ids, no verdicts)."""
    a = article.article
    # The lead sits next to an orange rule, like a pull quote.
    lead = Table([[Paragraph(escape(a.lead), s["lead"])]], colWidths=[width])
    lead.setStyle(
        TableStyle(
            [
                ("LINEBEFORE", (0, 0), (0, 0), 3, BRAND),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 1),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    cta = Table([[Paragraph(escape(a.call_to_action), s["cta"])]], colWidths=[width], cornerRadii=[6, 6, 6, 6])
    cta.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), BRAND),
                ("LEFTPADDING", (0, 0), (-1, -1), 16),
                ("RIGHTPADDING", (0, 0), (-1, -1), 16),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 13),
            ]
        )
    )
    return [
        Paragraph(escape(a.headline), s["headline"]),
        lead,
        Spacer(1, 16),
        *[Paragraph(escape(p), s["body"]) for p in a.body],
        Spacer(1, 10),
        KeepTogether([cta]),
    ]


# --- Page 2 on: the fact check ---------------------------------------------------------------


def _fact_check(article: ArticleResponse, context: Context | None, s: dict[str, ParagraphStyle], width: float) -> list[Flowable]:
    """The verdict, then every factual sentence -> the facts the checker cited -> exact quote, file and page."""
    facts: dict[str, tuple[Fact, str, str]] = {}
    if context:
        for sheet, doc in ((context.sender_facts, context.sender), (context.receiver_facts, context.receiver)):
            facts.update({f.id: (f, sheet.company_name, doc.filename) for f in sheet.facts})

    story: list[Flowable] = [
        _verdict(article, s, width),
        Spacer(1, 14),
        Paragraph("Sources", s["h2"]),
        Paragraph(
            "Every sentence that states a fact, with the facts behind it. Each quote was found word for word in the "
            "source PDF by code before the article was written; an independent AI check then matched sentence and facts."
            + ("" if context else " The source PDFs of this article are no longer stored, so only fact ids are listed."),
            s["intro"],
        ),
    ]
    claims = _factual_claims(article)
    if not claims:
        story.append(Paragraph("This article states no facts that need a source.", s["intro"]))
    for check in claims:
        story.append(KeepTogether(_claim(check, facts, s)))
    return story


def _verdict(article: ArticleResponse, s: dict[str, ParagraphStyle], width: float) -> Flowable:
    """The fact-check result in one box: green "Fact-checked" or red "Needs editor review", with the numbers."""
    claims = _factual_claims(article)
    backed = sum(c.verdict == "supported" for c in claims)
    ok = article.report.passed
    color = OK if ok else BAD
    title = "Fact-checked" if ok else "Needs editor review"
    rules = sum(r.ok for r in article.report.template_rules)
    text = (
        f'<font color="{_hex(color)}" size="15"><b>{title}</b></font><br/>'
        f"{backed} of {len(claims)} factual sentences backed by the source PDFs &middot; "
        f"{rules} of {len(article.report.template_rules)} template rules met<br/>"
        f'<font color="{_hex(MUTED)}">Article: &ldquo;{escape(article.article.headline)}&rdquo; &middot; '
        f"angle: &ldquo;{escape(article.prompt)}&rdquo;</font>"
    )
    box = Table([[_Mark(ok), Paragraph(text, s["verdict"])]], colWidths=[16 * mm, width - 16 * mm], cornerRadii=[6, 6, 6, 6])
    box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), OK_SOFT if ok else BAD_SOFT),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 11),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    return box


class _Mark(Flowable):
    """A drawn tick (passed) or cross (not passed) in a circle."""

    def __init__(self, ok: bool) -> None:
        super().__init__()
        self.ok = ok
        self.width = self.height = 9 * mm

    def draw(self) -> None:
        """Draw the verdict icon: a green circle with a tick (passed) or a red one with a cross."""
        c, r = self.canv, self.width / 2
        c.setFillColor(OK if self.ok else BAD)
        c.circle(r, r, r, stroke=0, fill=1)
        c.setStrokeColor(colors.white)
        c.setLineWidth(2.2)
        if self.ok:
            path = c.beginPath()
            path.moveTo(r - 7, r)
            path.lineTo(r - 2, r - 5)
            path.lineTo(r + 7, r + 5)
            c.drawPath(path, stroke=1, fill=0)
        else:
            c.line(r - 5, r - 5, r + 5, r + 5)
            c.line(r - 5, r + 5, r + 5, r - 5)


def _claim(check: ClaimCheck, facts: dict[str, tuple[Fact, str, str]], s: dict[str, ParagraphStyle]) -> list[Flowable]:
    """One sentence, its verdict when not backed, and each cited fact with quote, file and page."""
    parts: list[Flowable] = [Paragraph(f"&ldquo;{escape(check.sentence)}&rdquo;", s["sentence"])]
    if check.verdict == "unsupported":
        flag = f'<font color="{_hex(BAD)}">NOT BACKED: needs editor review.</font> {escape(check.reason)}'
        parts.append(Paragraph(flag, s["flag"]))
    for fid in check.evidence_fact_ids:
        if fid in facts:
            fact, company, filename = facts[fid]
            parts.append(
                Paragraph(
                    f"<b>{escape(fid)}</b> &middot; {escape(company)}: {escape(fact.statement)}<br/>"
                    f'<font color="{_hex(MUTED)}">&ldquo;{escape(fact.quote)}&rdquo; '
                    f"({escape(filename)}, page {fact.page})</font>",
                    s["fact"],
                )
            )
        else:
            parts.append(Paragraph(f"<b>{escape(fid)}</b>", s["fact"]))
    parts.append(Spacer(1, 9))
    return parts


# --- Page decorations: newsletter band, fact-check band and footer, watermark ----------------------------


@dataclass(frozen=True)
class _Pages:
    """What the page decorations need; its methods are reportlab's onPage callbacks."""

    sender: str
    receiver: str
    date: str
    passed: bool

    @classmethod
    def of(cls, article: ArticleResponse) -> "_Pages":
        """The header details every page needs (companies, date, passed), taken from the article."""
        return cls(
            sender=article.sender_company,
            receiver=article.receiver_company,
            date=article.created_at.strftime(DATE_FORMAT),
            passed=article.report.passed,
        )

    def newsletter(self, c: Canvas, doc: SimpleDocTemplate) -> None:
        """Page 1, for the client: the sender's band only. No footer, nothing internal."""
        c.saveState()
        self._band(c, self.sender, f"NEWSLETTER FOR {self.receiver.upper()}")
        if not self.passed:
            self._watermark(c)
        c.restoreState()

    def fact_check(self, c: Canvas, doc: SimpleDocTemplate) -> None:
        """Page 2 on, for the editor: a "FACT CHECK" band and a footer that says it is internal."""
        c.saveState()
        self._band(c, "FACT CHECK", f"{self.sender} for {self.receiver}  ·  for the editor, not for the client")
        c.setStrokeColor(LINE)
        c.setLineWidth(0.6)
        c.line(MARGIN_X, FOOTER_H, PAGE_W - MARGIN_X, FOOTER_H)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 8.5)
        y = FOOTER_H - 4 * mm
        c.drawString(MARGIN_X, y, "Fact check written by Lumen. Page 1 is the newsletter.")
        c.drawRightString(PAGE_W - MARGIN_X, y, f"page {doc.page}")
        if not self.passed:
            self._watermark(c)
        c.restoreState()

    def _band(self, c: Canvas, title: str, subtitle: str) -> None:
        """The orange band at the top of a page: title, subtitle and the date on the right."""
        c.setFillColor(BRAND)
        c.rect(0, PAGE_H - BAND_H, PAGE_W, BAND_H, stroke=0, fill=1)
        y = PAGE_H - BAND_H / 2 - 3.5
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(MARGIN_X, y, title)
        c.setFont("Helvetica", 9)
        c.drawString(MARGIN_X + c.stringWidth(title, "Helvetica-Bold", 13) + 10, y + 1, subtitle)
        c.drawRightString(PAGE_W - MARGIN_X, y + 1, self.date)

    @staticmethod
    def _watermark(c: Canvas) -> None:
        # Big and diagonal across the whole page, light enough to keep the text readable.
        """The diagonal "DRAFT - NEEDS EDITOR REVIEW" across the page, for articles that did not pass."""
        c.setFillColor(BAD)
        c.setFillAlpha(0.11)
        c.translate(PAGE_W / 2, PAGE_H / 2)
        c.rotate(52)
        c.setFont("Helvetica-Bold", 150)
        c.drawCentredString(0, 0, "DRAFT")
        c.setFont("Helvetica-Bold", 34)
        c.drawCentredString(0, -48, "NEEDS EDITOR REVIEW")
