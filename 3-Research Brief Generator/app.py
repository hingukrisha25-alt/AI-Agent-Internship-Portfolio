"""app.py - Market Insights: Research Brief Generator.

Run with:   py -m streamlit run app.py

How the project is organised (each file has one job):
    app.py             the web page (this file)
    factcheck.py       the accuracy rules: no source = the figure is left out
    report_builder.py  builds the on-screen preview, the TXT and the PDF
    sample_data.py     the illustrative demo content
    theme.py           the Botanical Editorial colours and styling
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from factcheck import (
    COL_CHECKED,
    COLUMNS,
    as_bool,
    check_all,
    check_statistic,
    clean_text,
    find_unsourced_figures,
    stats_from_records,
)
from report_builder import build_pdf, build_report, make_filename, to_html, to_txt
from sample_data import SAMPLE_STATISTICS, SAMPLE_TEXT
from theme import CSS, HERO, callout, esc, flat

st.set_page_config(
    page_title="Research Brief Generator | Market Insights",
    page_icon="\U0001F33F",
    layout="wide",
)
st.markdown(CSS, unsafe_allow_html=True)

# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------
TEXT_KEYS = [
    "topic", "objective", "author", "exec_summary", "overview",
    "trends", "opportunities", "challenges", "conclusion",
]
# Free-text boxes that are scanned for numbers (numbers must live in the Statistics table).
SCANNED = {
    "exec_summary": "Executive summary",
    "overview": "Market overview",
    "trends": "Market trends",
    "opportunities": "Opportunities",
    "challenges": "Challenges",
    "conclusion": "Conclusion",
}


# --------------------------------------------------------------------------
# Helpers for the statistics table
# --------------------------------------------------------------------------
def empty_stats_df() -> pd.DataFrame:
    return pd.DataFrame(
        {c: pd.Series(dtype="bool" if c == COL_CHECKED else "object") for c in COLUMNS}
    )


def normalise_df(df: pd.DataFrame) -> pd.DataFrame:
    """Make sure the table has the right columns and clean values (no NaN)."""
    df = df.copy()
    for c in COLUMNS:
        if c not in df.columns:
            df[c] = False if c == COL_CHECKED else ""
    df = df[COLUMNS]
    for c in COLUMNS:
        if c == COL_CHECKED:
            df[c] = df[c].map(as_bool).astype(bool)
        else:
            df[c] = df[c].map(clean_text).astype(object)
    return df.reset_index(drop=True)


# --------------------------------------------------------------------------
# Session state (the app's memory between clicks)
# --------------------------------------------------------------------------
for _key in TEXT_KEYS:
    st.session_state.setdefault(_key, "")
st.session_state.setdefault("is_sample", False)
st.session_state.setdefault("editor_version", 0)
if "stats_df" not in st.session_state:
    st.session_state["stats_df"] = empty_stats_df()


def load_sample() -> None:
    for key, value in SAMPLE_TEXT.items():
        st.session_state[key] = value
    st.session_state["stats_df"] = normalise_df(pd.DataFrame(SAMPLE_STATISTICS))
    st.session_state["editor_version"] += 1
    st.session_state["is_sample"] = True


def clear_all() -> None:
    for key in TEXT_KEYS:
        st.session_state[key] = ""
    st.session_state["stats_df"] = empty_stats_df()
    st.session_state["editor_version"] += 1
    st.session_state["is_sample"] = False


def warn_if_figures(key: str) -> None:
    """Show a warning under a text box if it contains numbers."""
    found = find_unsourced_figures(st.session_state[key])
    if found:
        st.markdown(
            callout(
                "warn",
                f"<b>Numbers found in this text:</b> {esc(', '.join(found))}. Free text cannot carry a "
                "source, so the brief cannot be generated with it. Remove the number, or enter it as a "
                "statistic (with its source) in step 3.",
            ),
            unsafe_allow_html=True,
        )


# --------------------------------------------------------------------------
# Header
# --------------------------------------------------------------------------
st.markdown(flat(HERO), unsafe_allow_html=True)

b1, b2, b3 = st.columns([1.2, 1, 3])
b1.button("Load illustrative sample", on_click=load_sample, key="btn_sample",
          help="Fills every step with demo content so you can see the app working.")
b2.button("Clear everything", on_click=clear_all, key="btn_clear")
b3.caption("The sample text is illustrative. Its two figures come from a real, linked source; "
           "a third made-up figure has no source on purpose, so you can see it being excluded.")

tab_topic, tab_findings, tab_stats, tab_brief, tab_research = st.tabs(
    ["1 · Topic & summary", "2 · Key findings", "3 · Statistics", "4 · Brief & download", "5 · Research guide"]
)

# --------------------------------------------------------------------------
# Step 5 - offline research outline helper
# --------------------------------------------------------------------------
with tab_research:
    st.markdown("### Research draft assistant")
    st.caption("Offline guided outline — this feature does not use an AI model or invent market facts.")
    st.markdown(
        callout("note", "Enter a topic in step 1, then create a structured research outline here. "
                        "Use the prompts to guide your research, verify every statistic against its original source, "
                        "and copy your reviewed writing into the relevant sections."),
        unsafe_allow_html=True,
    )
    if st.button("Create research outline", type="primary", key="make_research_outline"):
        topic = clean_text(st.session_state.get("topic", "")) or "[Enter your market topic]"
        st.session_state["research_outline"] = f"""RESEARCH OUTLINE: {topic}

1. RESEARCH OBJECTIVE
What do you want to understand about this market? Define the geography, time period and main research question.

2. EXECUTIVE SUMMARY
Summarise the most important findings after completing your research. Keep this section factual and concise.

3. MARKET OVERVIEW
- What products or services are included in this market?
- Which geography does the research cover?
- What factors influence demand and supply?

4. MARKET TRENDS
- What consumer or business behaviours are changing?
- What technologies, policies or products are influencing the market?
- What evidence supports each trend?

5. OPPORTUNITIES
- Which customer needs are not being met?
- Which products, services or regions may offer opportunities?
- What evidence supports these opportunities?

6. CHALLENGES
- What barriers affect adoption or growth?
- Are there affordability, infrastructure, regulatory or supply-chain issues?
- What evidence supports these challenges?

7. IMPORTANT STATISTICS TO RESEARCH
For every figure, record: metric, exact figure, unit, year, source/report name, original source URL and publication date.
Do not include a figure until you have opened the original source and confirmed that it supports the claim.

8. CONCLUSION
Summarise what the evidence suggests. Separate established findings from assumptions or future possibilities.

SOURCE QUALITY CHECK
[ ] Original source opened
[ ] Figure matches the source
[ ] Correct year, unit and geography
[ ] Source name and URL recorded
[ ] No unsupported numbers included
"""
    st.text_area("Editable research outline", key="research_outline", height=520)
    if st.session_state.get("research_outline"):
        st.download_button(
            "Download research outline", data=st.session_state["research_outline"].encode("utf-8"),
            file_name="market_research_outline.txt", mime="text/plain", key="download_research_outline",
        )

# --------------------------------------------------------------------------
# Step 1 - topic and summary
# --------------------------------------------------------------------------
with tab_topic:
    st.markdown("### Research topic")
    c1, c2 = st.columns([3, 2])
    c1.text_input("Market or industry", key="topic", placeholder="e.g. Plant-based food market")
    c2.text_input("Prepared by (optional)", key="author", placeholder="Your name")
    st.text_area("Research objective", key="objective", height=90,
                 placeholder="What do you want to find out, and why?")
    st.markdown("### Executive summary")
    st.markdown(
        callout("note", "<b>Write words, not numbers, in the text boxes.</b> Every figure goes into step 3, "
                        "where it gets a source. Years (like 2025) are fine."),
        unsafe_allow_html=True,
    )
    st.text_area("Short overview of the research", key="exec_summary", height=120,
                 placeholder="Two or three sentences summarising what the research shows.")
    warn_if_figures("exec_summary")
    st.text_area("Market overview", key="overview", height=120,
                 placeholder="A short description of the market: what it is and what shapes it.")
    warn_if_figures("overview")

# --------------------------------------------------------------------------
# Step 2 - key findings
# --------------------------------------------------------------------------
with tab_findings:
    st.markdown("### Key findings")
    st.caption("Write one point per line.")
    st.text_area("Market trends", key="trends", height=130,
                 placeholder="One trend per line")
    warn_if_figures("trends")
    c1, c2 = st.columns(2)
    with c1:
        st.text_area("Opportunities", key="opportunities", height=150, placeholder="One opportunity per line")
        warn_if_figures("opportunities")
    with c2:
        st.text_area("Challenges", key="challenges", height=150, placeholder="One challenge per line")
        warn_if_figures("challenges")
    st.markdown("### Conclusion")
    st.text_area("Conclusion", key="conclusion", height=110,
                 placeholder="What should the reader take away?", label_visibility="collapsed")
    warn_if_figures("conclusion")

# --------------------------------------------------------------------------
# Step 3 - statistics (the heart of the accuracy rules)
# --------------------------------------------------------------------------
with tab_stats:
    st.markdown("### Statistics")
    st.markdown(
        callout(
            "note",
            "<b>Every number needs proof of where it came from.</b> A figure appears in the brief only when "
            "it has a <b>source name</b> and the <b>original source URL</b>. Figures without both are "
            "excluded. The app checks that a link <i>looks</i> like a web address; it does not open it, so "
            "it cannot confirm the figure. Open the link yourself, then tick <i>I checked it</i>.",
        ),
        unsafe_allow_html=True,
    )

    flash = st.session_state.pop("flash", None)
    if flash:
        st.markdown(callout(flash[0], flash[1]), unsafe_allow_html=True)

    form_area = st.container()  # shown on top, filled in after the table below is read
    st.markdown("#### Your statistics")
    st.caption("Edit any cell. Add a row with the + at the bottom of the table. "
               "Select a row and press Delete to remove it.")
    edited = st.data_editor(
        normalise_df(st.session_state["stats_df"]),
        key=f"stats_editor_{st.session_state['editor_version']}",
        num_rows="dynamic",
        hide_index=True,
        column_config={
            "Metric": st.column_config.TextColumn("Metric", help="What the figure measures", width="medium"),
            "Figure": st.column_config.TextColumn("Figure", help="The number as written in the source"),
            "Unit": st.column_config.TextColumn("Unit", help="For example %, million cars, USD billion"),
            "Year": st.column_config.TextColumn("Year", help="The year the figure refers to"),
            "Source name": st.column_config.TextColumn("Source name", help="Report or organisation", width="medium"),
            "Source URL": st.column_config.TextColumn("Source URL", help="Link to the original source", width="medium"),
            "Publication date": st.column_config.TextColumn("Publication date", help="Optional, e.g. May 2025"),
            COL_CHECKED: st.column_config.CheckboxColumn(
                "I checked it", help="Tick only after you opened the link and confirmed the figure", default=False),
        },
    )
    stats = stats_from_records(normalise_df(edited).to_dict("records"))
    checks = check_all(stats)

    # ---- the "add a statistic" form (rendered above the table) ----
    with form_area:
        with st.form("add_stat", clear_on_submit=True):
            st.markdown("**Add a statistic**")
            f1, f2, f3, f4 = st.columns([3, 2, 2, 1.2])
            n_metric = f1.text_input("Metric", placeholder="What does the figure measure?")
            n_value = f2.text_input("Figure", placeholder="The number as written")
            n_unit = f3.text_input("Unit", placeholder="e.g. %, million units")
            n_year = f4.text_input("Year", placeholder="e.g. 2024")
            g1, g2, g3 = st.columns([2, 3, 1.5])
            n_source = g1.text_input("Source name", placeholder="Report or organisation")
            n_url = g2.text_input("Source URL", placeholder="https://... (the original source)")
            n_pub = g3.text_input("Publication date", placeholder="optional")
            n_checked = st.checkbox("I opened the link and confirmed this figure in the source")
            submitted = st.form_submit_button("Add statistic")

    if submitted:
        record = {
            "Metric": n_metric, "Figure": n_value, "Unit": n_unit, "Year": n_year,
            "Source name": n_source, "Source URL": n_url, "Publication date": n_pub,
            COL_CHECKED: n_checked,
        }
        new_stat = stats_from_records([record])[0]
        if new_stat.is_blank():
            st.session_state["flash"] = ("warn", "<b>Nothing added.</b> Fill in at least the metric and the figure.")
        else:
            result = check_statistic(new_stat)
            base = normalise_df(edited)
            st.session_state["stats_df"] = normalise_df(pd.concat([base, pd.DataFrame([record])], ignore_index=True))
            st.session_state["editor_version"] += 1
            if result.included:
                st.session_state["flash"] = ("ok", "<b>Added.</b> This figure will appear in the brief with its citation.")
            else:
                st.session_state["flash"] = (
                    "warn",
                    "<b>Added, but excluded from the brief for now.</b> " + esc(" ".join(result.problems)),
                )
        st.rerun()

    # ---- fact-check table ----
    st.markdown("#### Fact-check")
    if not checks:
        st.markdown(callout("note", "No statistics yet. Add one above, or load the illustrative sample."),
                    unsafe_allow_html=True)
    else:
        for c in checks:
            if not c.included:
                label = c.statistic.metric or "(no metric)"
                st.markdown(
                    callout("warn", f"<b>Row {c.row} - \"{esc(label)}\" is excluded from the report.</b> "
                                    + esc(" ".join(c.problems))),
                    unsafe_allow_html=True,
                )
        table = pd.DataFrame([
            {
                "Row": c.row,
                "Status": c.status,
                "Metric": c.statistic.metric or "-",
                "Figure": c.statistic.figure_text or "-",
                "Still needed": " ".join(c.problems) if c.problems else "Nothing - ready for the brief",
            }
            for c in checks
        ])
        st.dataframe(table, hide_index=True)
        advice = [f"Row {c.row}: {w}" for c in checks if c.included for w in c.warnings]
        if advice:
            st.caption("Tips (do not block the brief): " + " | ".join(advice))

# --------------------------------------------------------------------------
# Step 4 - brief, preview and downloads
# --------------------------------------------------------------------------
with tab_brief:
    included = [c for c in checks if c.included]
    excluded = [c for c in checks if not c.included]
    text_issues = {k: find_unsourced_figures(st.session_state[k]) for k in SCANNED}
    text_issues = {k: v for k, v in text_issues.items() if v}

    st.markdown("### Your brief")
    st.markdown(
        flat(f"""
        <div class="mi-cards">
          <div class="mi-card"><div class="n">{len(included)}</div><div class="l">figures included, each with a source</div></div>
          <div class="mi-card {'bad' if excluded else ''}"><div class="n">{len(excluded)}</div><div class="l">figures excluded (no complete source)</div></div>
          <div class="mi-card {'bad' if text_issues else ''}"><div class="n">{len(text_issues)}</div><div class="l">text boxes containing unsourced numbers</div></div>
        </div>
        """),
        unsafe_allow_html=True,
    )

    blockers = []
    if not clean_text(st.session_state["topic"]):
        blockers.append("Enter a market or industry in step 1.")
    for key, found in text_issues.items():
        blockers.append(f"{SCANNED[key]} contains numbers ({', '.join(found)}). Remove them or add them as sourced statistics in step 3.")

    for c in excluded:
        st.markdown(
            callout("warn", f"<b>Excluded from the brief:</b> row {c.row} \"{esc(c.statistic.metric or '(no metric)')}\" - "
                            + esc(" ".join(c.problems))),
            unsafe_allow_html=True,
        )
    for message in blockers:
        st.markdown(callout("warn", "<b>Fix this to generate the brief:</b> " + esc(message)), unsafe_allow_html=True)

    st.checkbox(
        "This brief contains illustrative sample content (adds a label to the report)",
        key="is_sample",
        help="Switched on automatically by the sample button. Switch it off when the brief contains your own research.",
    )

    pdf_bytes, txt_bytes, pages, report = b"", b"", 0, None
    if not blockers:
        try:
            report = build_report(
                topic=st.session_state["topic"],
                objective=st.session_state["objective"],
                executive_summary=st.session_state["exec_summary"],
                market_overview=st.session_state["overview"],
                trends=st.session_state["trends"],
                opportunities=st.session_state["opportunities"],
                challenges=st.session_state["challenges"],
                conclusion=st.session_state["conclusion"],
                statistics=stats,
                author=st.session_state["author"],
                is_sample=st.session_state["is_sample"],
            )
            pdf_bytes, pages = build_pdf(report)
            txt_bytes = to_txt(report).encode("utf-8-sig")
        except Exception as error:  # show a friendly message instead of a crash
            report = None
            st.markdown(callout("warn", "<b>The brief could not be created.</b> " + esc(str(error))),
                        unsafe_allow_html=True)

    ready = report is not None
    if ready and pages > 1:
        st.markdown(
            callout("warn", f"<b>This brief needs {pages} pages</b> even with the smallest text. "
                            "Shorten the text to fit on one page."),
            unsafe_allow_html=True,
        )
    elif ready:
        st.markdown(callout("ok", "<b>Ready.</b> The brief fits on one A4 page."), unsafe_allow_html=True)

    d1, d2, d3 = st.columns([1, 1, 3])
    d1.download_button(
        "Download PDF", data=pdf_bytes, mime="application/pdf", disabled=not ready, key="dl_pdf",
        file_name=make_filename(st.session_state["topic"], "pdf"),
    )
    d2.download_button(
        "Download TXT", data=txt_bytes, mime="text/plain", disabled=not ready, key="dl_txt",
        file_name=make_filename(st.session_state["topic"], "txt"),
    )
    d3.caption("The preview below updates automatically as you type. The downloads contain exactly what you see.")

    if ready:
        st.markdown(to_html(report), unsafe_allow_html=True)
    else:
        st.markdown(callout("note", "The preview appears here once the points above are fixed."),
                    unsafe_allow_html=True)
