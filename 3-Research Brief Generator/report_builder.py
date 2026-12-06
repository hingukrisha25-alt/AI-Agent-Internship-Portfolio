"""report_builder.py - turns the user's inputs into a finished brief.

Three outputs are produced from ONE Report object, so they always agree:
  * to_html(report)  -> the on-screen preview
  * to_txt(report)   -> the plain-text download
  * build_pdf(report)-> the one-page PDF download (ReportLab)

Only statistics that passed the fact-check (see factcheck.py) are put into the
Report. A figure without a source never reaches any of the three outputs.
"""
from __future__ import annotations

import html
import io
import re
import textwrap
from dataclasses import dataclass, field, replace
from datetime import date
from typing import Dict, List, Optional, Tuple
from xml.sax.saxutils import escape as xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from factcheck import Statistic, check_all
from sample_data import SAMPLE_NOTICE

VERIFY_NOTE = (
    "Source links were supplied by the author of this brief. Market Insights does "
    "not open links or independently verify figures - open each link to check the original."
)

# Botanical Editorial palette
IVORY = colors.HexColor("#F5F3E9")
FOREST = colors.HexColor("#344E41")
SAGE = colors.HexColor("#A3B18A")
TERRACOTTA = colors.HexColor("#C97855")
CARD = colors.HexColor("#FFFEFA")
CHARCOAL = colors.HexColor("#292D29")
MUTED = colors.HexColor("#5C6B5F")
BAND = colors.HexColor("#EDEAD9")
NOTICE_BG = colors.HexColor("#F3E0D3")


# --------------------------------------------------------------------------
# The Report object
# --------------------------------------------------------------------------
@dataclass
class Reference:
    number: int
    title: str
    url: str
    published: str = ""
    checked: bool = False  # True only if the author ticked "I checked it" for every figure using it


@dataclass
class Report:
    topic: str
    objective: str
    executive_summary: List[str]
    market_overview: List[str]
    trends: List[str]
    opportunities: List[str]
    challenges: List[str]
    conclusion: List[str]
    statistics: List[Statistic] = field(default_factory=list)  # included figures only
    references: List[Reference] = field(default_factory=list)
    author: str = ""
    date_text: str = ""
    is_sample: bool = False

    @property
    def title(self) -> str:
        return f"{self.topic}: Market Research Brief"

    def reference(self, number: Optional[int]) -> Optional[Reference]:
        for ref in self.references:
            if ref.number == number:
                return ref
        return None


def split_paragraphs(text: str) -> List[str]:
    """One paragraph per non-empty line."""
    return [" ".join(line.split()) for line in (text or "").splitlines() if line.strip()]


def split_bullets(text: str) -> List[str]:
    """One bullet per non-empty line. A leading '-', '*' or bullet sign is removed."""
    items = []
    for raw in (text or "").splitlines():
        line = " ".join(raw.split()).lstrip("-*•· ").strip()
        if line:
            items.append(line)
    return items


def _normalise_url(url: str) -> str:
    return url.strip().rstrip("/")


def build_report(
    topic: str,
    objective: str,
    executive_summary: str,
    market_overview: str,
    trends: str,
    opportunities: str,
    challenges: str,
    conclusion: str,
    statistics: List[Statistic],
    author: str = "",
    is_sample: bool = False,
    today: Optional[date] = None,
) -> Report:
    """Assemble the Report. Statistics without a valid source are left out."""
    references: List[Reference] = []
    ref_by_url: Dict[str, Reference] = {}
    included: List[Statistic] = []

    for check in check_all(statistics):
        if not check.included:
            continue  # no source -> never shown in the report
        stat = replace(check.statistic)
        key = _normalise_url(stat.source_url)
        ref = ref_by_url.get(key)
        if ref is None:
            ref = Reference(
                number=len(references) + 1,
                title=stat.source_name,
                url=stat.source_url,
                published=stat.published,
                checked=stat.checked_by_author,
            )
            references.append(ref)
            ref_by_url[key] = ref
        else:
            ref.checked = ref.checked and stat.checked_by_author
            if not ref.published and stat.published:
                ref.published = stat.published
        stat.ref_no = ref.number
        included.append(stat)

    when = (today or date.today()).strftime("%d %B %Y").lstrip("0")
    return Report(
        topic=" ".join((topic or "").split()),
        objective=" ".join((objective or "").split()),
        executive_summary=split_paragraphs(executive_summary),
        market_overview=split_paragraphs(market_overview),
        trends=split_bullets(trends),
        opportunities=split_bullets(opportunities),
        challenges=split_bullets(challenges),
        conclusion=split_paragraphs(conclusion),
        statistics=included,
        references=references,
        author=" ".join((author or "").split()),
        date_text=when,
        is_sample=is_sample,
    )


def make_filename(topic: str, extension: str, today: Optional[date] = None) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (topic or "").lower()).strip("-")[:40] or "brief"
    stamp = (today or date.today()).strftime("%Y%m%d")
    return f"market-insights_{slug}_{stamp}.{extension}"


def _published_text(stat: Statistic, ref: Optional[Reference]) -> str:
    return stat.published or (ref.published if ref else "")


# --------------------------------------------------------------------------
# Plain text (TXT)
# --------------------------------------------------------------------------
def to_txt(report: Report) -> str:
    width = 78
    out: List[str] = []

    def heading(text: str) -> None:
        out.extend(["", text.upper(), "-" * len(text)])

    def paragraphs(items: List[str]) -> None:
        if not items:
            out.append("(not provided)")
        for item in items:
            out.extend(textwrap.wrap(item, width) or [""])
            out.append("")
        if items:
            out.pop()

    def bullets(items: List[str]) -> None:
        if not items:
            out.append("(not provided)")
        for item in items:
            out.append(textwrap.fill(item, width, initial_indent="  - ", subsequent_indent="    "))

    out.append("MARKET INSIGHTS | RESEARCH BRIEF")
    out.append("=" * width)
    out.extend(textwrap.wrap(report.title.upper(), width))
    out.append("=" * width)
    if report.is_sample:
        out.append("")
        out.extend(textwrap.wrap("*** " + SAMPLE_NOTICE + " ***", width))
    if report.objective:
        out.append("")
        out.extend(textwrap.wrap("Research objective: " + report.objective, width))
    meta = f"Date: {report.date_text}"
    if report.author:
        meta += f"   |   Prepared by: {report.author}"
    out.append(meta)

    heading("Executive summary")
    paragraphs(report.executive_summary)

    heading("Market overview")
    paragraphs(report.market_overview)

    heading("Key findings (market trends)")
    bullets(report.trends)

    heading("Important statistics")
    if not report.statistics:
        out.append("(no sourced statistics included)")
    for stat in report.statistics:
        ref = report.reference(stat.ref_no)
        line = f"  - {stat.metric}: {stat.figure_text}"
        if stat.year:
            line += f" ({stat.year})"
        line += f" [{stat.ref_no}]"
        out.append(textwrap.fill(line, width, subsequent_indent="    "))

    heading("Opportunities")
    bullets(report.opportunities)
    heading("Challenges")
    bullets(report.challenges)

    heading("Conclusion")
    paragraphs(report.conclusion)

    heading("References")
    if not report.references:
        out.append("(none - no figures were included)")
    for ref in report.references:
        line = f"[{ref.number}] {ref.title}"
        if ref.published:
            line += f" (published {ref.published})"
        if ref.checked:
            line += " - checked by the author"
        out.append(textwrap.fill(line, width, subsequent_indent="    "))
        out.append("    " + ref.url)
    out.append("")
    out.extend(textwrap.wrap(VERIFY_NOTE, width))
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------
# HTML preview (shown inside the Streamlit page)
# --------------------------------------------------------------------------
def _h(text: str) -> str:
    # '$' is escaped so Streamlit never mistakes it for maths markup.
    return html.escape(str(text), quote=True).replace("$", "&#36;")


def _cite_html(ref: Optional[Reference]) -> str:
    if ref is None:
        return ""
    return (
        f'<sup><a class="cite" href="{_h(ref.url)}" target="_blank" '
        f'rel="noopener noreferrer" title="{_h(ref.title)}">[{ref.number}]</a></sup>'
    )


def to_html(report: Report) -> str:
    """HTML for the on-screen preview. Written as one block with no blank lines."""
    p: List[str] = ['<div class="brief">']
    p.append('<div class="brief-eyebrow">Market Insights &middot; Research brief</div>')
    p.append(f'<div class="brief-title">{_h(report.title)}</div>')
    if report.objective:
        p.append(f'<div class="brief-obj"><b>Research objective:</b> {_h(report.objective)}</div>')
    meta = _h(report.date_text)
    if report.author:
        meta += f" &middot; Prepared by {_h(report.author)}"
    p.append(f'<div class="brief-meta">{meta}</div>')
    if report.is_sample:
        p.append(f'<div class="brief-notice">{_h(SAMPLE_NOTICE)}</div>')

    def section(title: str) -> None:
        p.append(f'<div class="brief-h">{_h(title)}</div>')

    def paras(items: List[str]) -> None:
        if not items:
            p.append('<p class="brief-empty">Not provided.</p>')
        for item in items:
            p.append(f'<p class="brief-p">{_h(item)}</p>')

    def bullets(items: List[str]) -> str:
        if not items:
            return '<p class="brief-empty">Not provided.</p>'
        return '<ul class="brief-ul">' + "".join(f"<li>{_h(i)}</li>" for i in items) + "</ul>"

    section("Executive summary")
    paras(report.executive_summary)
    section("Market overview")
    paras(report.market_overview)
    section("Key findings")
    p.append(bullets(report.trends))

    section("Important statistics")
    if report.statistics:
        p.append('<table class="brief-table"><tr><th>Metric</th><th>Figure</th><th>Year</th><th>Source</th></tr>')
        for stat in report.statistics:
            ref = report.reference(stat.ref_no)
            pub = _published_text(stat, ref)
            source = _cite_html(ref) + " " + _h(ref.title if ref else "")
            if pub:
                source += f' <span class="brief-muted">(published {_h(pub)})</span>'
            p.append(
                f"<tr><td>{_h(stat.metric)}</td><td><b>{_h(stat.figure_text)}</b></td>"
                f'<td>{_h(stat.year or "-")}</td><td>{source}</td></tr>'
            )
        p.append("</table>")
    else:
        p.append(
            '<p class="brief-empty">No sourced statistics are included. '
            "Add a figure together with its source name and URL in the Statistics step.</p>"
        )

    section("Opportunities and challenges")
    p.append(
        '<div class="brief-two">'
        f'<div><div class="brief-sub">Opportunities</div>{bullets(report.opportunities)}</div>'
        f'<div><div class="brief-sub">Challenges</div>{bullets(report.challenges)}</div>'
        "</div>"
    )

    section("Conclusion")
    paras(report.conclusion)

    section("References")
    if not report.references:
        p.append('<p class="brief-empty">None - no figures were included.</p>')
    for ref in report.references:
        line = f"<b>[{ref.number}]</b> {_h(ref.title)}"
        if ref.published:
            line += f" (published {_h(ref.published)})"
        line += (
            f' &ndash; <a href="{_h(ref.url)}" target="_blank" rel="noopener noreferrer">{_h(ref.url)}</a>'
        )
        if ref.checked:
            line += ' <span class="brief-muted">(checked by the author)</span>'
        p.append(f'<div class="brief-ref">{line}</div>')
    p.append(f'<div class="brief-note">{_h(VERIFY_NOTE)}</div>')
    p.append("</div>")
    return "".join(p)


# --------------------------------------------------------------------------
# PDF (ReportLab)
# --------------------------------------------------------------------------
MARGIN = 15 * mm
TOP_MARGIN = 19 * mm
BOTTOM_MARGIN = 14 * mm
# The PDF starts at full size. If the content does not fit on one page,
# the text is shrunk step by step (never below 76%).
_SCALES = (1.0, 0.94, 0.88, 0.82, 0.76)

# ReportLab's built-in fonts only support Western characters, so a few common
# symbols are swapped for readable text and anything else becomes '?'.
_PDF_REPLACEMENTS = {
    "₹": "INR ", "€": "EUR ", "→": "->", "✓": "(checked)",
    "‑": "-", "−": "-", " ": " ", "•": "-",
    "≤": "<=", "≥": ">=", " ": " ", "​": "",
}


def pdf_text(text: str) -> str:
    """Make text safe for ReportLab's built-in fonts."""
    text = str(text)
    for old, new in _PDF_REPLACEMENTS.items():
        text = text.replace(old, new)
    return text.encode("cp1252", errors="replace").decode("cp1252")


def _esc(text: str) -> str:
    """Escape text for use inside a ReportLab Paragraph."""
    return xml_escape(pdf_text(text))


def _attr(url: str) -> str:
    return xml_escape(url, {'"': "&quot;"})


def _link(url: str, label_markup: str) -> str:
    return f'<a href="{_attr(url)}" color="#C97855">{label_markup}</a>'


def _styles(scale: float) -> Dict[str, ParagraphStyle]:
    def sz(value: float) -> float:
        return round(value * scale, 2)

    body = dict(fontName="Helvetica", fontSize=sz(8.4), leading=sz(11.4), textColor=CHARCOAL)
    return {
        "title": ParagraphStyle("title", fontName="Times-Bold", fontSize=sz(21), leading=sz(25),
                                textColor=FOREST, spaceAfter=sz(3)),
        "objective": ParagraphStyle("objective", fontName="Times-Italic", fontSize=sz(10),
                                    leading=sz(13), textColor=CHARCOAL, spaceAfter=sz(2)),
        "meta": ParagraphStyle("meta", fontName="Helvetica", fontSize=sz(7.2), leading=sz(9),
                               textColor=MUTED, spaceAfter=sz(2)),
        "notice": ParagraphStyle("notice", fontName="Helvetica-Bold", fontSize=sz(7.4),
                                 leading=sz(9.4), textColor=CHARCOAL, backColor=NOTICE_BG,
                                 borderPadding=sz(3), spaceBefore=sz(5), spaceAfter=sz(4)),
        "h": ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=sz(8), leading=sz(10),
                            textColor=FOREST, spaceBefore=sz(7), spaceAfter=sz(1), keepWithNext=1),
        "body": ParagraphStyle("body", spaceAfter=sz(2.2), **body),
        "muted": ParagraphStyle("muted", fontName="Helvetica-Oblique", fontSize=sz(8),
                                leading=sz(10.5), textColor=MUTED),
        "bullet": ParagraphStyle("bullet", leftIndent=sz(9), bulletIndent=0, bulletFontName="Helvetica-Bold",
                                 bulletColor=TERRACOTTA, spaceAfter=sz(1.6), **body),
        "th": ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=sz(7.2), leading=sz(9),
                             textColor=IVORY),
        "th2": ParagraphStyle("th2", fontName="Helvetica-Bold", fontSize=sz(7.6), leading=sz(9.5),
                              textColor=TERRACOTTA),
        "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=sz(8), leading=sz(10.2),
                               textColor=CHARCOAL),
        "ref": ParagraphStyle("ref", fontName="Helvetica", fontSize=sz(7.3), leading=sz(9.4),
                              textColor=CHARCOAL, spaceAfter=sz(1.6)),
        "note": ParagraphStyle("note", fontName="Helvetica-Oblique", fontSize=sz(6.9), leading=sz(8.8),
                               textColor=MUTED, spaceBefore=sz(3)),
    }


def _draw_page(canvas, report: Report, page_number: int) -> None:
    """Background, green header band and footer for each page."""
    width, height = A4
    canvas.saveState()
    canvas.setFillColor(IVORY)
    canvas.rect(0, 0, width, height, stroke=0, fill=1)
    canvas.setFillColor(FOREST)
    canvas.rect(0, height - 11 * mm, width, 11 * mm, stroke=0, fill=1)
    canvas.setFillColor(TERRACOTTA)
    canvas.rect(0, height - 12 * mm, width, 1 * mm, stroke=0, fill=1)
    canvas.setFillColor(IVORY)
    canvas.setFont("Helvetica-Bold", 7.5)
    canvas.drawString(MARGIN, height - 7.2 * mm, "MARKET INSIGHTS  |  RESEARCH BRIEF")
    canvas.setFont("Helvetica", 7.5)
    canvas.drawRightString(width - MARGIN, height - 7.2 * mm, pdf_text(report.date_text))
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 6.6)
    canvas.drawString(MARGIN, 8 * mm, "Market Insights - Research Brief Generator")
    canvas.drawRightString(width - MARGIN, 8 * mm, f"Page {page_number}")
    canvas.restoreState()


def _story(report: Report, st: Dict[str, ParagraphStyle], width: float, scale: float) -> list:
    pad = 3.2 * scale

    def P(text: str, style: str, bullet: Optional[str] = None) -> Paragraph:
        return Paragraph(_esc(text), st[style], bulletText=bullet)

    def section(title: str) -> list:
        rule = HRFlowable(width="100%", thickness=0.7, color=SAGE, spaceBefore=1, spaceAfter=3 * scale)
        return [Paragraph(title.upper(), st["h"]), rule]

    def paragraphs(items: List[str]) -> list:
        return [P(i, "body") for i in items] or [P("Not provided.", "muted")]

    flow: list = []
    flow.append(P(report.title, "title"))
    if report.objective:
        flow.append(Paragraph("<b>Research objective:</b> " + _esc(report.objective), st["objective"]))
    meta = report.date_text + (f"  |  Prepared by {report.author}" if report.author else "")
    flow.append(P(meta, "meta"))
    if report.is_sample:
        flow.append(P(SAMPLE_NOTICE, "notice"))

    flow += section("Executive summary") + paragraphs(report.executive_summary)
    flow += section("Market overview") + paragraphs(report.market_overview)

    flow += section("Key findings")
    flow += [P(t, "bullet", "•") for t in report.trends] or [P("Not provided.", "muted")]

    # ---- statistics table, every figure has a clickable citation ----
    flow += section("Important statistics")
    if report.statistics:
        rows = [[Paragraph(h, st["th"]) for h in ("METRIC", "FIGURE", "YEAR", "SOURCE")]]
        for stat in report.statistics:
            ref = report.reference(stat.ref_no)
            published = _published_text(stat, ref)
            source = ""
            if ref:
                source = _link(ref.url, f"<b>[{ref.number}]</b>") + " " + _esc(ref.title)
            if published:
                source += f' <font color="#5C6B5F">(published {_esc(published)})</font>'
            rows.append([
                Paragraph(_esc(stat.metric), st["cell"]),
                Paragraph(f"<b>{_esc(stat.figure_text)}</b>", st["cell"]),
                Paragraph(_esc(stat.year or "-"), st["cell"]),
                Paragraph(source, st["cell"]),
            ])
        table = Table(rows, colWidths=[width * 0.30, width * 0.22, width * 0.08, width * 0.40], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), FOREST),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [CARD, BAND]),
            ("BOX", (0, 0), (-1, -1), 0.6, SAGE),
            ("LINEBELOW", (0, 1), (-1, -2), 0.4, SAGE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), pad),
            ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]))
        flow.append(table)
    else:
        flow.append(P("No sourced statistics are included. Add a figure together with its source "
                      "name and URL in the Statistics step.", "muted"))

    # ---- opportunities and challenges, side by side ----
    flow += section("Opportunities and challenges")
    opps, chal = report.opportunities, report.challenges
    if opps or chal:
        rows = [[Paragraph("OPPORTUNITIES", st["th2"]), Paragraph("CHALLENGES", st["th2"])]]
        for i in range(max(len(opps), len(chal))):
            left = P(opps[i], "bullet", "•") if i < len(opps) else ""
            right = P(chal[i], "bullet", "•") if i < len(chal) else ""
            rows.append([left, right])
        two = Table(rows, colWidths=[width / 2, width / 2])
        two.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), CARD),
            ("BOX", (0, 0), (-1, -1), 0.6, SAGE),
            ("LINEAFTER", (0, 0), (0, -1), 0.4, SAGE),
            ("LINEBELOW", (0, 0), (-1, 0), 0.6, TERRACOTTA),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 2.2 * scale),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.2 * scale),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ]))
        flow.append(two)
    else:
        flow.append(P("Not provided.", "muted"))

    flow += section("Conclusion") + paragraphs(report.conclusion)

    # ---- references with clickable links ----
    flow += section("References")
    if not report.references:
        flow.append(P("None - no figures were included.", "muted"))
    for ref in report.references:
        text = f"<b>[{ref.number}]</b> " + _esc(ref.title)
        if ref.published:
            text += f" (published {_esc(ref.published)})"
        text += " - " + _link(ref.url, _esc(ref.url))
        if ref.checked:
            text += ' <font color="#5C6B5F">(checked by the author)</font>'
        flow.append(Paragraph(text, st["ref"]))
    flow.append(Spacer(1, 1))
    flow.append(P(VERIFY_NOTE, "note"))
    return flow


def _render_pdf(report: Report, scale: float) -> Tuple[bytes, int]:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=TOP_MARGIN,
        bottomMargin=BOTTOM_MARGIN,
        title=pdf_text(report.title),
        author="Market Insights",
        subject="One-page market research brief",
    )
    page_count = [0]

    def draw(canvas, _doc) -> None:
        page_count[0] += 1
        _draw_page(canvas, report, page_count[0])

    width = A4[0] - 2 * MARGIN
    doc.build(_story(report, _styles(scale), width, scale), onFirstPage=draw, onLaterPages=draw)
    return buffer.getvalue(), page_count[0]


def build_pdf(report: Report) -> Tuple[bytes, int]:
    """Return (pdf_bytes, number_of_pages).

    Tries full size first, then smaller text, until the brief fits on one page.
    If it still does not fit at the smallest size it runs to more pages, and the
    app tells the user to shorten the text.
    """
    result: Tuple[bytes, int] = (b"", 0)
    for scale in _SCALES:
        result = _render_pdf(report, scale)
        if result[1] <= 1:
            break
    return result
