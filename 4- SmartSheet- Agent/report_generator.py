"""
report_generator.py - turns analysis results into a report and download files.
Every number and task name comes from the AnalysisResult of the uploaded file.
"""

import io
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate

from analyzer import ERROR, WARNING

MAX_ATTENTION = 10

ACTIONS = {
    "Missing Task ID": "Give every task a unique Task ID.",
    "Duplicate Task ID": "Review duplicate Task IDs and give each task its own ID.",
    "Missing Task Name": "Add a clear name to each unnamed task.",
    "Missing Due Date": "Agree on and enter the missing due dates.",
    "Invalid Date Format": "Correct invalid dates, preferably as YYYY-MM-DD.",
    "Overdue Task": "Follow up on overdue tasks: finish them, or agree on new due dates.",
    "Invalid Status": "Change invalid statuses to Not Started, In Progress, Completed or On Hold.",
    "Progress Out of Range": "Keep progress values between 0 and 100.",
    "Invalid Progress Value": "Replace text in the progress column with a number.",
    "Due Date Before Start Date": "Check start and due dates that are in the wrong order.",
    "Missing Assigned Person": "Assign a responsible person to each unassigned task.",
    "Invalid Priority": "Change invalid priorities to Low, Medium, High or Critical.",
    "Completed Below 100%": "Confirm whether 'Completed' tasks are really finished, then fix status or progress.",
    "Not Started With Progress": "Update the status of tasks that have already begun, or fix their progress.",
    "Missing Start Date": "Enter the missing start dates.",
    "Missing Progress": "Enter the missing progress values.",
    "Duplicate Record": "Check repeated records and remove extra copies after confirming.",
}


def attention_list(result):
    """Rows with critical errors, overdue and high priority tasks first."""
    items = []
    for row, group in result.exceptions.groupby("Row_Number"):
        errors = group[group["Severity"] == ERROR]
        if errors.empty:
            continue
        record = result.data.loc[row]
        priority = str(record["Priority"]).strip().lower()
        rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(priority, 4)
        overdue = "Overdue Task" in set(errors["Exception_Type"])
        items.append(((not overdue, rank, -len(errors), row), {
            "row": row,
            "id": str(record["Task_ID"]).strip() or "(no ID)",
            "name": str(record["Task_Name"]).strip() or "(no name)",
            "person": str(record["Assigned_To"]).strip() or "(unassigned)",
            "priority": str(record["Priority"]).strip() or "(none)",
            "issues": ", ".join(errors["Exception_Type"]),
        }))
    return [item for _, item in sorted(items, key=lambda pair: pair[0])]


def recommended_actions(result):
    summary = sorted(result.type_summary(), key=lambda s: (s[1] != ERROR, -s[2], s[0]))
    actions = [ACTIONS[name] for name, _, _ in summary]
    if not actions:
        return ["No corrections are needed. Run this check again after the next update."]
    actions.append("After making corrections in your own copy, upload it again to confirm.")
    return actions


def report_sections(result):
    """The report as a list of (title, lines)."""
    rating, reason = result.health()
    common = [f"- {name} ({severity}): {count}" for name, severity, count in result.type_summary()[:5]]
    attention = attention_list(result)
    tasks = [f"{n}. Row {t['row']} | {t['id']} | {t['name']} | {t['person']} | "
             f"Priority: {t['priority']} | {t['issues']}"
             for n, t in enumerate(attention[:MAX_ATTENTION], start=1)]
    if len(attention) > MAX_ATTENTION:
        tasks.append(f"...and {len(attention) - MAX_ATTENTION} more record(s) with critical errors. "
                     "See the exceptions CSV.")
    return [
        ("Details", [f"Spreadsheet: {result.filename}",
                     f"Analysed on: {result.analysed_at:%d %B %Y, %I:%M %p}",
                     f"Overdue checked against: {result.today:%d %B %Y}"]),
        ("Summary", [f"Total records analysed: {result.total_records}",
                     f"Valid records (no exceptions): {result.valid_records}",
                     f"Records with exceptions: {len(result.flagged_rows)}",
                     f"Total exceptions: {result.total_exceptions}",
                     f"Critical errors: {result.error_count}",
                     f"Warnings: {result.warning_count}"]),
        ("Overall spreadsheet health", [f"{rating}. {reason}"]),
        ("Most common exception types", common or ["None."]),
        ("Important tasks requiring attention", tasks or ["No records have critical errors."]),
        ("Recommended next actions",
         [f"{n}. {a}" for n, a in enumerate(recommended_actions(result), start=1)]),
    ]


def text_report(result):
    parts = ["SMARTSHEET AGENT - STATUS REPORT", "=" * 32]
    for title, lines in report_sections(result):
        parts += ["", title.upper(), "-" * len(title), *lines]
    return "\n".join(parts) + "\n"


def pdf_report(result):
    """The same report as a PDF file (returned as bytes)."""
    def safe(text):      # the built-in PDF font supports Western European characters only
        return escape(text.encode("cp1252", errors="replace").decode("cp1252"))

    buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    story = [Paragraph("SmartSheet Agent - Status Report", styles["Title"])]
    for title, lines in report_sections(result):
        story.append(Paragraph(safe(title), styles["Heading2"]))
        story += [Paragraph(safe(line), styles["BodyText"]) for line in lines]
    SimpleDocTemplate(buffer, pagesize=A4, title="SmartSheet Agent Status Report").build(story)
    return buffer.getvalue()


def _write_sheet(sheet, header, rows, severity_column=None):
    sheet.append(header)
    for row in rows:
        sheet.append([None] * len(header))
        for column, value in enumerate(row, start=1):
            cell = sheet.cell(sheet.max_row, column)
            if isinstance(value, str):
                cell.value = ILLEGAL_CHARACTERS_RE.sub("", value)
                cell.data_type = "s"             # text is never run as an Excel formula
            else:
                cell.value = value
            cell.alignment = Alignment(vertical="top", wrap_text=True)
        if severity_column is not None:
            color = {ERROR: "FDE2E2", WARNING: "FFF3CD"}.get(row[severity_column])
            if color:
                for cell in sheet[sheet.max_row]:
                    cell.fill = PatternFill("solid", fgColor=color)
    for number, title in enumerate(header, start=1):
        cell = sheet.cell(1, number)
        cell.data_type = "s"
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="14315C")
        width = 60 if "Explanation" in str(title) else 22
        sheet.column_dimensions[get_column_letter(number)].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions


def analysed_excel(result):
    """Excel file: all records with exception columns, plus the exception list."""
    table = result.analysed_table()
    columns = list(table.columns)
    result_column = len(result.data.columns) + 1      # position of Record_Result
    book = Workbook()
    first = book.active
    first.title = "Analysed Records"
    _write_sheet(first, columns, table.astype(object).values.tolist(), result_column)
    problems = result.exceptions
    _write_sheet(book.create_sheet("Exceptions"), list(problems.columns),
                 problems.astype(object).values.tolist(), list(problems.columns).index("Severity"))
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def exceptions_csv(result):
    table = result.exceptions.copy()
    # Stop Excel from running text such as "=1+1" as a formula.
    for column in ("Task_ID", "Task_Name"):
        table[column] = table[column].map(
            lambda v: "'" + v if v.startswith(("=", "+", "-", "@")) else v)
    return table.to_csv(index=False).encode("utf-8-sig")
