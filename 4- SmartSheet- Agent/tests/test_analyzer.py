"""
Run from the SmartSheet_Agent folder:    py -m unittest discover -s tests -v
"""

import csv
import io
import sys
import unittest
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from analyzer import (ERROR, REQUIRED_COLUMNS, WARNING, SpreadsheetError,  # noqa: E402
                      analyze_file, load_spreadsheet)
from report_generator import (analysed_excel, exceptions_csv, pdf_report,  # noqa: E402
                              text_report)

NOW = datetime(2026, 12, 5, 10, 0)        # fixed date, so tests never expire
TEST_FILE = PROJECT / "tests" / "test_data.csv"
HEADER = ",".join(REQUIRED_COLUMNS)


def run(*rows):
    """Analyses a small CSV built from the given rows."""
    return analyze_file("\n".join([HEADER, *rows]).encode(), "mini.csv", NOW)


def excel_bytes(rows):
    book = Workbook()
    for row in rows:
        book.active.append(row)
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


class LoadingTests(unittest.TestCase):
    def test_load_csv(self):
        data = load_spreadsheet(TEST_FILE.read_bytes(), "test_data.csv")
        self.assertEqual(len(data), 15)
        self.assertEqual(list(data.columns), REQUIRED_COLUMNS)
        self.assertEqual(data.index[0], 2)

    def test_load_excel_with_dates_and_percent(self):
        content = excel_bytes([REQUIRED_COLUMNS,
                               ["X1", "Excel task", "Om", datetime(2026, 1, 1),
                                datetime(2027, 1, 1), "In Progress", "Low", 0.5]])
        book = load_workbook(io.BytesIO(content))
        book.active["H2"].number_format = "0%"
        buffer = io.BytesIO()
        book.save(buffer)
        result = analyze_file(buffer.getvalue(), "a.xlsx", NOW)
        self.assertEqual(result.data.loc[2, "Due_Date"], "2027-01-01")
        self.assertEqual(result.data.loc[2, "Progress_Percentage"], "50")
        self.assertEqual(result.total_exceptions, 0)

    def test_sample_file(self):
        result = analyze_file((PROJECT / "sample_data.csv").read_bytes(), "sample_data.csv", NOW)
        self.assertEqual(result.total_records, 30)
        self.assertEqual(result.valid_records, 14)
        self.assertEqual(result.total_exceptions, 16)
        self.assertEqual((result.error_count, result.warning_count), (12, 4))


class RuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = analyze_file(TEST_FILE.read_bytes(), "test_data.csv", NOW)

    def rows(self, kind):
        table = self.result.exceptions
        return sorted(table[table["Exception_Type"] == kind]["Row_Number"])

    def test_missing_values(self):
        self.assertEqual(self.rows("Missing Task ID"), [3])
        self.assertEqual(self.rows("Missing Task Name"), [4])
        self.assertEqual(self.rows("Missing Assigned Person"), [5])
        self.assertEqual(self.rows("Missing Due Date"), [6])

    def test_invalid_date(self):
        self.assertEqual(self.rows("Invalid Date Format"), [7])

    def test_duplicate_ids(self):
        self.assertEqual(self.rows("Duplicate Task ID"), [15, 16])

    def test_overdue(self):
        self.assertEqual(self.rows("Overdue Task"), [8])

    def test_due_today_and_completed_are_not_overdue(self):
        result = run("1,Today,A,2026-01-01,05/12/2026,In Progress,Low,5",
                     "2,Done,A,2026-01-01,01-02-2026,Completed,Low,100")
        self.assertEqual(result.total_exceptions, 0)

    def test_invalid_status_and_priority(self):
        self.assertEqual(self.rows("Invalid Status"), [9])
        self.assertEqual(self.rows("Invalid Priority"), [10])

    def test_progress_rules(self):
        self.assertEqual(self.rows("Progress Out of Range"), [11, 12])
        self.assertEqual(self.rows("Completed Below 100%"), [13])
        self.assertEqual(self.rows("Not Started With Progress"), [14])

    def test_progress_text_and_empty(self):
        result = run("1,a,A,2026-01-01,2027-01-01,In Progress,Low,half",
                     "2,b,A,2026-01-01,2027-01-01,In Progress,Low,nan",
                     "3,c,A,2026-01-01,2027-01-01,In Progress,Low,")
        self.assertEqual(list(result.exceptions["Exception_Type"]),
                         ["Invalid Progress Value", "Invalid Progress Value", "Missing Progress"])

    def test_duplicate_record(self):
        line = "1,Same,A,2026-01-01,2027-01-01,In Progress,Low,5"
        result = run(line, line)
        self.assertEqual(sum(result.exceptions["Exception_Type"] == "Duplicate Record"), 2)

    def test_summary(self):
        r = self.result
        self.assertEqual((r.total_records, r.valid_records), (15, 1))
        self.assertEqual(r.error_count + r.warning_count, r.total_exceptions)
        self.assertEqual(sum(count for _, _, count in r.type_summary()), r.total_exceptions)
        severities = dict((name, level) for name, level, _ in r.type_summary())
        self.assertEqual(severities["Overdue Task"], ERROR)
        self.assertEqual(severities["Invalid Priority"], WARNING)

    def test_original_data_not_changed(self):
        before = TEST_FILE.read_bytes()
        original = self.result.data.copy()
        self.result.analysed_table()
        analysed_excel(self.result)
        self.assertEqual(TEST_FILE.read_bytes(), before)
        self.assertTrue(self.result.data.equals(original))


class OutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = analyze_file(TEST_FILE.read_bytes(), "test_data.csv", NOW)

    def test_text_report(self):
        report = text_report(self.result)
        for text in ["test_data.csv", "05 December 2026", "Total records analysed: 15",
                     f"Total exceptions: {self.result.total_exceptions}", "Late task"]:
            self.assertIn(text, report)

    def test_downloads(self):
        self.assertTrue(pdf_report(self.result).startswith(b"%PDF"))
        book = load_workbook(io.BytesIO(analysed_excel(self.result)))
        self.assertEqual(book["Analysed Records"].max_row, 16)
        self.assertEqual(book["Exceptions"].max_row, self.result.total_exceptions + 1)
        rows = list(csv.reader(io.StringIO(exceptions_csv(self.result).decode("utf-8-sig"))))
        self.assertEqual(len(rows), self.result.total_exceptions + 1)

    def test_formulas_are_not_executed(self):
        result = run("1,=2+2,,2026-01-01,2027-01-01,In Progress,Low,5")
        sheet = load_workbook(io.BytesIO(analysed_excel(result)))["Analysed Records"]
        self.assertEqual(sheet["B2"].data_type, "s")
        self.assertIn(b"'=2+2", exceptions_csv(result))

    def test_clean_file(self):
        result = run("1,Fine,A,2026-01-01,2027-01-01,In Progress,Low,5")
        self.assertEqual(result.health()[0], "Excellent")
        self.assertIn("No corrections are needed", text_report(result))
        self.assertTrue(pdf_report(result))
        self.assertTrue(analysed_excel(result))


class BadFileTests(unittest.TestCase):
    def assert_message(self, content, name, expected):
        with self.assertRaises(SpreadsheetError) as caught:
            analyze_file(content, name, NOW)
        self.assertIn(expected, str(caught.exception))

    def test_bad_files(self):
        self.assert_message(b"", "a.csv", "empty")
        self.assert_message(b"\n\n", "a.csv", "empty")
        self.assert_message(HEADER.encode(), "a.csv", "no records")
        self.assert_message(b"Task_ID,Task_Name\n1,a", "a.csv", "Missing required columns")
        self.assert_message(b"hello", "a.pdf", "Unsupported file format")
        self.assert_message(b"hello", "a.xls", "save it as .xlsx")
        self.assert_message(b"not an excel file", "a.xlsx", "could not be read")
        self.assert_message(b"\x00\x01\x02", "a.csv", "not a readable CSV")
        self.assert_message((HEADER + "\n1,2,3,4,5,6,7,8,extra").encode(), "a.csv", "more values")
        self.assert_message((HEADER + '\n"1,broken').encode(), "a.csv", "badly formatted")
        self.assert_message(excel_bytes([]), "a.xlsx", "empty")


if __name__ == "__main__":
    unittest.main()
