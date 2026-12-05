"""
app.py - the web dashboard of SmartSheet Agent.

Run with:   py -m streamlit run app.py
"""

import hashlib
from datetime import date
from pathlib import Path

import streamlit as st

from analyzer import (ERROR, VALID_PRIORITIES, VALID_STATUSES, WARNING,
                      SpreadsheetError, analyze_file)
from report_generator import (analysed_excel, exceptions_csv, pdf_report,
                              report_sections, text_report)

SAMPLE_FILE = Path(__file__).parent / "sample_data.csv"
ICONS = {ERROR: "🔴 Critical Error", WARNING: "🟡 Warning"}

CSS = """
<style>
.block-container { max-width: 1100px; padding-top: 3.5rem; }
.hero { background: linear-gradient(120deg, #14315c, #2c5aa0); color: #fff;
        padding: 26px 30px; border-radius: 16px; margin-bottom: 18px; }
.hero .name { font-size: 2rem; font-weight: 800; }
.hero .sub { font-size: 1.1rem; font-weight: 600; color: #cfe0ff; }
.hero .about { margin-top: 8px; font-size: .95rem; opacity: .93; }
.cards { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin: 6px 0 14px; }
.card { background: #fff; border: 1px solid #dbe6f7; border-top: 4px solid #2c5aa0;
        border-radius: 12px; padding: 14px; box-shadow: 0 3px 12px rgba(20,49,92,.06); }
.card.red { border-top-color: #c0392b; }
.card.amber { border-top-color: #d99100; }
.card.green { border-top-color: #228b5b; }
.card .label { font-size: .8rem; color: #5b6b85; font-weight: 600; }
.card .value { font-size: 1.9rem; font-weight: 800; color: #14315c; }
@media (max-width: 760px) { .cards { grid-template-columns: repeat(2, 1fr); } }
</style>
"""


def metric_cards(result):
    cards = [("Total records analysed", result.total_records, ""),
             ("Valid records", result.valid_records, "green"),
             ("Total exceptions", result.total_exceptions, ""),
             ("Critical errors", result.error_count, "red"),
             ("Warnings", result.warning_count, "amber")]
    html = "".join(f'<div class="card {color}"><div class="label">{label}</div>'
                   f'<div class="value">{value}</div></div>' for label, value, color in cards)
    st.markdown(f'<div class="cards">{html}</div>', unsafe_allow_html=True)


def show_rules():
    with st.expander("How are records checked?"):
        st.markdown(
            f"""
**Overdue rule:** a task is overdue when its **Due_Date is before today's date**
({date.today():%d %B %Y}, taken from your computer) and its Status is **not Completed**.
A task due today is not overdue.

**Critical errors:** missing Task ID, task name or due date; duplicate Task ID; invalid date;
due date before start date; overdue task; invalid status; progress that is not a number or is
outside 0-100.

**Warnings:** missing assigned person, start date or progress; invalid priority; Completed with
progress below 100%; Not Started with progress above 0%; completely repeated record.

**Accepted statuses:** {", ".join(VALID_STATUSES)}  
**Accepted priorities:** {", ".join(VALID_PRIORITIES)}  
**Accepted dates:** YYYY-MM-DD, DD-MM-YYYY, DD/MM/YYYY, or real Excel date cells.

Capital letters and extra spaces are ignored. Your uploaded file is never changed.
""")


def show_exceptions(result, key):
    st.subheader("Exception Analysis")
    if result.exceptions.empty:
        st.success("No exceptions found. Every record passed all checks.")
        return
    severities = [s for s in (ERROR, WARNING) if s in set(result.exceptions["Severity"])]
    types = sorted(set(result.exceptions["Exception_Type"]))
    left, right = st.columns(2)
    chosen_severity = left.multiselect("Filter by severity", severities,
                                       placeholder="All severities", key=f"sev{key}")
    chosen_types = right.multiselect("Filter by exception type", types,
                                     placeholder="All types", key=f"type{key}")
    table = result.exceptions
    if chosen_severity:
        table = table[table["Severity"].isin(chosen_severity)]
    if chosen_types:
        table = table[table["Exception_Type"].isin(chosen_types)]
    st.caption(f"Showing {len(table)} of {result.total_exceptions} exceptions. "
               "Row numbers match your spreadsheet (row 1 is the header).")
    if table.empty:
        st.info("No exceptions match these filters.")
        return
    view = table.rename(columns={"Row_Number": "Row", "Task_ID": "Task ID",
                                 "Task_Name": "Task Name", "Exception_Type": "Exception Type"})
    view["Severity"] = view["Severity"].map(ICONS)
    st.dataframe(view, hide_index=True)


def show_report(result):
    st.subheader("Status Report")
    rating, reason = result.health()
    box = {"Excellent": st.success, "Good": st.success,
           "Needs Attention": st.warning, "Poor": st.error}[rating]
    box(f"Overall spreadsheet health: {rating}. {reason}")
    with st.expander("Read the full report", expanded=True):
        for title, lines in report_sections(result):
            st.markdown(f"**{title}**")
            st.code("\n".join(lines), language=None, wrap_lines=True)


def show_downloads(result):
    st.subheader("Download Results")
    base = Path(result.filename).stem
    excel_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    first, second, third, fourth = st.columns(4)
    first.download_button("📊 Analysed Excel", analysed_excel(result),
                          f"{base}_analysed.xlsx", excel_type)
    second.download_button("⚠️ Exceptions CSV", exceptions_csv(result),
                           f"{base}_exceptions.csv", "text/csv")
    third.download_button("📝 Report TXT", text_report(result).encode("utf-8"),
                          f"{base}_report.txt", "text/plain")
    try:
        fourth.download_button("📄 Report PDF", pdf_report(result),
                               f"{base}_report.pdf", "application/pdf")
    except Exception as error:
        fourth.warning(f"PDF could not be created: {error}")


def get_result(uploaded):
    """Analyses a file once, so filtering does not change the report time."""
    content = uploaded.getvalue()
    key = hashlib.sha256(content + uploaded.name.encode()).hexdigest() + date.today().isoformat()
    if st.session_state.get("key") != key:
        st.session_state["result"] = analyze_file(content, uploaded.name)
        st.session_state["key"] = key
    return st.session_state["result"], key[:12]


def main():
    st.set_page_config(page_title="SmartSheet Agent", page_icon="📋", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        '<div class="hero"><div class="name">SmartSheet Agent</div>'
        '<div class="sub">Spreadsheet Monitoring &amp; Workflow Automation</div>'
        '<div class="about">Upload a task spreadsheet. The agent checks every record, flags '
        "problems, sorts them by type and severity, and writes a status report.</div></div>",
        unsafe_allow_html=True)

    st.subheader("Upload Spreadsheet")
    left, right = st.columns([3, 1])
    uploaded = left.file_uploader("Upload a CSV or Excel (.xlsx) file")
    if SAMPLE_FILE.is_file():
        right.download_button("⬇️ Sample spreadsheet", SAMPLE_FILE.read_bytes(),
                              "sample_data.csv", "text/csv")
    else:
        right.warning("sample_data.csv is missing from the project folder.")
    show_rules()

    if uploaded is None:
        st.info("No file uploaded yet. Upload your spreadsheet, or download the sample first "
                "and upload it to see a demonstration.")
        return

    st.write("Uploaded file:")
    st.code(uploaded.name, language=None)
    try:
        result, key = get_result(uploaded)
    except SpreadsheetError as error:
        st.error(str(error))
        return
    except Exception as error:      # last safety net: explain instead of crashing
        st.error(f"The file could not be analysed ({type(error).__name__}: {error}). "
                 "Please check the file and try again.")
        return

    st.subheader("Dashboard")
    metric_cards(result)
    with st.expander("View uploaded data (unchanged)"):
        st.dataframe(result.data)
    show_exceptions(result, key)
    show_report(result)
    show_downloads(result)


if __name__ == "__main__":
    main()
