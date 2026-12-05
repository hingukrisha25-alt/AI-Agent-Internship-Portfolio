"""
analyzer.py - reads a spreadsheet and checks every record against fixed rules.

The original file is only READ. It is never changed, and no value is
silently corrected.
"""

import csv
import io
import math
import zipfile
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

REQUIRED_COLUMNS = [
    "Task_ID", "Task_Name", "Assigned_To", "Start_Date",
    "Due_Date", "Status", "Priority", "Progress_Percentage",
]
VALID_STATUSES = ["Not Started", "In Progress", "Completed", "On Hold"]
VALID_PRIORITIES = ["Low", "Medium", "High", "Critical"]
DATE_FORMATS = ["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"]
DATE_HELP = "Use YYYY-MM-DD, DD-MM-YYYY or DD/MM/YYYY."

ERROR = "Critical Error"
WARNING = "Warning"

# Every exception type and how serious it is.
SEVERITY = {
    "Missing Task ID": ERROR,
    "Duplicate Task ID": ERROR,
    "Missing Task Name": ERROR,
    "Missing Due Date": ERROR,
    "Invalid Date Format": ERROR,
    "Overdue Task": ERROR,
    "Invalid Status": ERROR,
    "Progress Out of Range": ERROR,
    "Invalid Progress Value": ERROR,
    "Due Date Before Start Date": ERROR,
    "Missing Assigned Person": WARNING,
    "Invalid Priority": WARNING,
    "Completed Below 100%": WARNING,
    "Not Started With Progress": WARNING,
    "Missing Start Date": WARNING,
    "Missing Progress": WARNING,
    "Duplicate Record": WARNING,
}

EXCEPTION_COLUMNS = ["Row_Number", "Task_ID", "Task_Name",
                     "Exception_Type", "Severity", "Explanation"]


class SpreadsheetError(Exception):
    """A problem with the file itself, with a message the user can understand."""


@dataclass
class AnalysisResult:
    filename: str
    analysed_at: datetime
    today: date
    data: pd.DataFrame          # the original records (unchanged)
    exceptions: pd.DataFrame    # one line per problem found

    @property
    def total_records(self):
        return len(self.data)

    @property
    def flagged_rows(self):
        return set(self.exceptions["Row_Number"])

    @property
    def valid_records(self):
        return self.total_records - len(self.flagged_rows)

    @property
    def total_exceptions(self):
        return len(self.exceptions)

    @property
    def error_count(self):
        return int((self.exceptions["Severity"] == ERROR).sum())

    @property
    def warning_count(self):
        return int((self.exceptions["Severity"] == WARNING).sum())

    @property
    def rows_with_errors(self):
        errors = self.exceptions[self.exceptions["Severity"] == ERROR]
        return len(set(errors["Row_Number"]))

    def type_summary(self):
        """Exception types with their severity and count, most common first."""
        counts = Counter(self.exceptions["Exception_Type"])
        ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        return [(name, SEVERITY[name], count) for name, count in ordered]

    def health(self):
        """Returns (rating, reason)."""
        if self.total_exceptions == 0:
            return "Excellent", "No exceptions were found."
        share = self.rows_with_errors / self.total_records
        if self.rows_with_errors == 0:
            return "Good", "There are warnings but no critical errors."
        percent = f"{share:.0%} of records have at least one critical error."
        if share <= 0.20:
            return "Needs Attention", percent
        return "Poor", percent

    def analysed_table(self):
        """A copy of the original data with extra columns describing problems."""
        table = self.data.copy()
        grouped = {row: group for row, group in self.exceptions.groupby("Row_Number")}
        extra = {"Row_Number": [], "Record_Result": [], "Exception_Count": [],
                 "Exception_Types": [], "Exception_Explanations": []}
        for row in table.index:
            group = grouped.get(row)
            extra["Row_Number"].append(row)
            if group is None:
                values = ["Valid", 0, "", ""]
            else:
                worst = ERROR if (group["Severity"] == ERROR).any() else WARNING
                values = [worst, len(group), "; ".join(group["Exception_Type"]),
                          " ".join(group["Explanation"])]
            for key, value in zip(list(extra)[1:], values):
                extra[key].append(value)
        for name, values in extra.items():
            column = name
            while column in table.columns:       # never overwrite the user's own column
                column = "Agent_" + column
            table[column] = values
        return table


# --------------------------------------------------------------- loading files
def _cell_to_text(value, number_format="General"):
    """Turns an Excel cell value into text without losing information."""
    if value is None:
        return ""
    if isinstance(value, datetime):
        if value.time() == datetime.min.time():
            return value.date().isoformat()
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "%" in (number_format or ""):         # Excel stores 50% as 0.5
            value = round(value * 100, 6)
        if isinstance(value, float) and value.is_integer():
            value = int(value)
    return str(value)


def _read_csv(content):
    if b"\x00" in content:
        raise SpreadsheetError("This is not a readable CSV file. In Excel, use "
                               "File > Save As > CSV UTF-8, then upload it again.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("cp1252", errors="replace")
    first_line = text.split("\n", 1)[0]
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
    try:
        return list(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True))
    except csv.Error as error:
        raise SpreadsheetError(f"The CSV file is damaged or badly formatted: {error}.") from error


def _read_excel(content):
    try:
        workbook = load_workbook(io.BytesIO(content), data_only=True)
        sheet = workbook.worksheets[0]           # the first sheet is analysed
        return [[_cell_to_text(c.value, c.number_format) for c in row] for row in sheet.iter_rows()]
    except (zipfile.BadZipFile, KeyError, OSError, ValueError, IndexError, SyntaxError) as error:
        raise SpreadsheetError("This Excel file could not be read. It may be damaged, password "
                               "protected, or not a real .xlsx file.") from error


def _column_key(name):
    return name.strip().lower().replace(" ", "_")


def load_spreadsheet(content, filename):
    """
    content: the file as bytes.   filename: used to find the file type.
    Returns a table of text values. The index is the row number in the spreadsheet.
    """
    extension = Path(filename).suffix.lower()
    if extension not in (".csv", ".xlsx"):
        hint = " Open it in Excel and save it as .xlsx." if extension == ".xls" else ""
        raise SpreadsheetError(f"Unsupported file format '{extension or 'none'}'. "
                               f"Please upload a .csv or .xlsx file.{hint}")
    if not content:
        raise SpreadsheetError("The uploaded file is empty.")

    rows = _read_csv(content) if extension == ".csv" else _read_excel(content)
    if not rows or not any(cell.strip() for cell in rows[0]):
        raise SpreadsheetError("The spreadsheet is empty, or its first row has no column names.")

    header = [cell.strip() for cell in rows[0]]
    while header and not header[-1]:
        header.pop()
    standard = {_column_key(c): c for c in REQUIRED_COLUMNS}
    header = [standard.get(_column_key(h), h or f"Column_{i + 1}") for i, h in enumerate(header)]

    repeated = sorted(name for name, count in Counter(header).items() if count > 1)
    if repeated:
        raise SpreadsheetError("These column names appear more than once: " + ", ".join(repeated))
    missing = [c for c in REQUIRED_COLUMNS if c not in header]
    if missing:
        raise SpreadsheetError("Missing required columns: " + ", ".join(missing)
                               + ". Download the sample spreadsheet to see the correct layout.")

    records, numbers = [], []
    for number, row in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in row):
            continue                              # completely blank line
        if any(cell.strip() for cell in row[len(header):]):
            raise SpreadsheetError(f"Row {number} has more values than there are columns. "
                                   "Check for extra commas or data without a column name.")
        row = list(row[:len(header)])
        records.append(row + [""] * (len(header) - len(row)))
        numbers.append(number)
    if not records:
        raise SpreadsheetError("The spreadsheet has column names but no records.")
    return pd.DataFrame(records, columns=header, index=numbers)


# -------------------------------------------------------------------- checking
def parse_date(text):
    """Returns a date, or None when the text is not a real date in an accepted format."""
    for pattern in DATE_FORMATS:
        try:
            return datetime.strptime(text.strip(), pattern).date()
        except ValueError:
            continue
    return None


def parse_progress(text):
    """Returns a number, or None when the text is not a number."""
    cleaned = text.strip().removesuffix("%").strip()
    try:
        number = float(cleaned)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _match(value, allowed):
    """Finds a value in a list, ignoring capital letters and extra spaces."""
    wanted = " ".join(value.split()).lower()
    return next((item for item in allowed if item.lower() == wanted), None)


def check_record(record, today):
    """Checks one record. Returns a list of (exception type, explanation)."""
    v = {name: str(record[name]).strip() for name in REQUIRED_COLUMNS}
    found = []

    if not v["Task_ID"]:
        found.append(("Missing Task ID", "Task_ID is empty."))
    if not v["Task_Name"]:
        found.append(("Missing Task Name", "Task_Name is empty."))
    if not v["Assigned_To"]:
        found.append(("Missing Assigned Person", "No person is assigned to this task."))

    status = _match(v["Status"], VALID_STATUSES)
    if status is None:
        shown = f"'{v['Status']}' is not a valid status" if v["Status"] else "Status is empty"
        found.append(("Invalid Status", f"{shown}. Use: {', '.join(VALID_STATUSES)}."))
    if _match(v["Priority"], VALID_PRIORITIES) is None:
        shown = f"'{v['Priority']}' is not a valid priority" if v["Priority"] else "Priority is empty"
        found.append(("Invalid Priority", f"{shown}. Use: {', '.join(VALID_PRIORITIES)}."))

    dates = {}
    for column in ("Start_Date", "Due_Date"):
        label = column.replace("_", " ")
        if not v[column]:
            kind = "Missing Start Date" if column == "Start_Date" else "Missing Due Date"
            found.append((kind, f"{label} is empty."))
            continue
        dates[column] = parse_date(v[column])
        if dates[column] is None:
            found.append(("Invalid Date Format", f"{label} '{v[column]}' is not a valid date. {DATE_HELP}"))

    start, due = dates.get("Start_Date"), dates.get("Due_Date")
    if start and due and due < start:
        found.append(("Due Date Before Start Date",
                      f"Due date {due.isoformat()} is earlier than start date {start.isoformat()}."))
    if due and due < today and status != "Completed":
        days = (today - due).days
        found.append(("Overdue Task", f"Due on {due.isoformat()}, {days} day(s) ago, "
                                      "and not marked Completed."))

    if not v["Progress_Percentage"]:
        found.append(("Missing Progress", "Progress_Percentage is empty."))
        return found
    progress = parse_progress(v["Progress_Percentage"])
    if progress is None:
        found.append(("Invalid Progress Value",
                      f"Progress '{v['Progress_Percentage']}' is not a number."))
        return found
    if not 0 <= progress <= 100:
        found.append(("Progress Out of Range", f"Progress {progress:g}% is outside 0 to 100."))
    if status == "Completed" and progress < 100:
        found.append(("Completed Below 100%", f"Marked Completed but progress is {progress:g}%."))
    if status == "Not Started" and progress > 0:
        found.append(("Not Started With Progress", f"Marked Not Started but progress is {progress:g}%."))
    return found


def analyze(data, filename, now=None):
    """Runs every check on every record. 'now' can be fixed for testing."""
    if data.empty:
        raise SpreadsheetError("There are no records to analyse.")
    now = now or datetime.now()
    today = now.date()

    # Checks that compare rows with each other
    ids = {row: str(value).strip().lower() for row, value in data["Task_ID"].items()}
    id_rows, record_rows = {}, {}
    for row, task_id in ids.items():
        if task_id:
            id_rows.setdefault(task_id, []).append(row)
    for row, values in zip(data.index, data.itertuples(index=False)):
        record_rows.setdefault(tuple(str(x).strip() for x in values), []).append(row)

    results = []
    for row, record in zip(data.index, data.to_dict("records")):
        problems = check_record(record, today)
        same_id = id_rows.get(ids[row], [])
        if len(same_id) > 1:
            others = ", ".join(str(r) for r in same_id if r != row)
            problems.append(("Duplicate Task ID",
                             f"Task ID '{str(record['Task_ID']).strip()}' is also used in row(s) {others}."))
        copies = record_rows[tuple(str(record[c]).strip() for c in data.columns)]
        if len(copies) > 1:
            others = ", ".join(str(r) for r in copies if r != row)
            problems.append(("Duplicate Record", f"This whole record is repeated in row(s) {others}."))
        for kind, explanation in problems:
            results.append([row, str(record["Task_ID"]).strip(), str(record["Task_Name"]).strip(),
                            kind, SEVERITY[kind], explanation])

    exceptions = pd.DataFrame(results, columns=EXCEPTION_COLUMNS)
    return AnalysisResult(filename, now, today, data.copy(), exceptions)


def analyze_file(content, filename, now=None):
    return analyze(load_spreadsheet(content, filename), filename, now)
