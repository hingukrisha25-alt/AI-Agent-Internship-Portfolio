"""Tests for the accuracy rules and the report outputs.

Run from the project folder (PowerShell / PyCharm terminal):
    py -m unittest discover -s tests -v
"""
import os
import re
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from factcheck import (  # noqa: E402
    COLUMNS,
    STATUS_INCLUDED,
    STATUS_INCLUDED_CHECKED,
    STATUS_NO_SOURCE,
    check_all,
    check_statistic,
    check_url,
    find_unsourced_figures,
    stats_from_records,
)
from report_builder import build_pdf, build_report, make_filename, to_html, to_txt  # noqa: E402
from sample_data import SAMPLE_STATISTICS, SAMPLE_TEXT  # noqa: E402

IEA_URL = "https://www.iea.org/reports/global-ev-outlook-2025/executive-summary"


def sample_report(extra_text=None, stats=None, is_sample=True):
    text = dict(SAMPLE_TEXT)
    text.update(extra_text or {})
    stats = stats_from_records(SAMPLE_STATISTICS) if stats is None else stats
    return build_report(
        topic=text["topic"], objective=text["objective"],
        executive_summary=text["exec_summary"], market_overview=text["overview"],
        trends=text["trends"], opportunities=text["opportunities"],
        challenges=text["challenges"], conclusion=text["conclusion"],
        statistics=stats, author=text["author"], is_sample=is_sample,
        today=date(2026, 12, 6),
    )


def count_pdf_pages(data):
    try:
        from pypdf import PdfReader
        import io
        return len(PdfReader(io.BytesIO(data)).pages)
    except ImportError:
        return len(re.findall(rb"/Type\s*/Page\b", data))


class UrlTests(unittest.TestCase):
    def test_good_urls(self):
        self.assertTrue(check_url(IEA_URL)[0])
        self.assertTrue(check_url("http://www.who.int/data")[0])

    def test_bad_urls(self):
        for bad in ["", "iea.org/report", "ftp://iea.org/x", "https://localhost/x",
                    "https://www.example.com/report", "https://nodots/x",
                    "https://a b.com", "javascript:alert(1)"]:
            self.assertFalse(check_url(bad)[0], bad)


class StatisticTests(unittest.TestCase):
    def test_figure_without_source_is_excluded(self):
        # The assignment example: "Market growth: 20% in 2025" must ask for a source.
        stat = stats_from_records([{"Metric": "Market growth", "Figure": "20", "Unit": "%", "Year": "2025"}])[0]
        check = check_statistic(stat)
        self.assertFalse(check.included)
        self.assertEqual(check.status, STATUS_NO_SOURCE)
        self.assertTrue(any("source name" in p.lower() for p in check.problems))
        self.assertTrue(any("url" in p.lower() for p in check.problems))

    def test_name_without_url_is_excluded(self):
        stat = stats_from_records([{"Metric": "m", "Figure": "1", "Source name": "Some report"}])[0]
        self.assertFalse(check_statistic(stat).included)

    def test_url_without_name_is_excluded(self):
        stat = stats_from_records([{"Metric": "m", "Figure": "1", "Source URL": IEA_URL}])[0]
        self.assertFalse(check_statistic(stat).included)

    def test_complete_statistic_is_included_but_never_called_verified(self):
        rec = dict(SAMPLE_STATISTICS[0])
        check = check_statistic(stats_from_records([rec])[0])
        self.assertTrue(check.included)
        self.assertEqual(check.status, STATUS_INCLUDED)
        self.assertIn("not independently verified", check.status)
        self.assertNotIn("verified by", check.status.lower())

    def test_checked_by_author_only_when_ticked(self):
        rec = dict(SAMPLE_STATISTICS[0], **{"I checked it": True})
        check = check_statistic(stats_from_records([rec])[0])
        self.assertEqual(check.status, STATUS_INCLUDED_CHECKED)

    def test_blank_rows_ignored_and_row_numbers_kept(self):
        stats = stats_from_records([{}, dict(SAMPLE_STATISTICS[0])])
        checks = check_all(stats)
        self.assertEqual(len(checks), 1)
        self.assertEqual(checks[0].row, 2)

    def test_nan_values_are_handled(self):
        nan = float("nan")
        stat = stats_from_records([{"Metric": "m", "Figure": 5.0, "Year": 2024.0,
                                    "Source name": nan, "Source URL": None,
                                    "I checked it": nan}])[0]
        self.assertEqual(stat.value, "5")
        self.assertEqual(stat.year, "2024")
        self.assertEqual(stat.source_name, "")
        self.assertFalse(stat.checked_by_author)

    def test_sample_columns_match(self):
        for row in SAMPLE_STATISTICS:
            self.assertEqual(list(row.keys()), COLUMNS)


class TextFigureTests(unittest.TestCase):
    def test_numbers_found(self):
        self.assertIn("20%", find_unsourced_figures("Growth hit 20% last year"))
        self.assertTrue(find_unsourced_figures("About 3 million buyers"))
        self.assertTrue(find_unsourced_figures("worth 1,200 units"))

    def test_years_and_plain_words_allowed(self):
        self.assertEqual(find_unsourced_figures("Strong growth since 2024 and into 2030"), [])
        self.assertEqual(find_unsourced_figures("Growth is accelerating"), [])

    def test_sample_text_has_no_figures(self):
        for key, value in SAMPLE_TEXT.items():
            self.assertEqual(find_unsourced_figures(value), [], key)


class ReportTests(unittest.TestCase):
    def test_unsourced_figure_never_reaches_any_output(self):
        report = sample_report()
        self.assertEqual(len(report.statistics), 2)  # the 3rd sample row has no source
        txt = to_txt(report)
        page = to_html(report)
        self.assertNotIn("ILLUSTRATIVE ONLY", txt)
        self.assertNotIn("ILLUSTRATIVE ONLY", page)
        self.assertNotIn("market growth", txt.lower())

    def test_figures_carry_citations_and_links(self):
        report = sample_report()
        txt = to_txt(report)
        self.assertIn("more than 17 million cars (2024) [1]", txt)
        self.assertIn("more than 20% (2024) [1]", txt)
        self.assertIn("[1] IEA, Global EV Outlook 2025", txt)
        self.assertIn(IEA_URL, txt)
        page = to_html(report)
        self.assertIn(f'href="{IEA_URL}"', page)
        self.assertEqual(len(report.references), 1)  # same source is listed once

    def test_all_required_sections_present(self):
        report = sample_report()
        txt = to_txt(report).upper()
        for name in ["EXECUTIVE SUMMARY", "MARKET OVERVIEW", "KEY FINDINGS", "IMPORTANT STATISTICS",
                     "OPPORTUNITIES", "CHALLENGES", "CONCLUSION", "REFERENCES"]:
            self.assertIn(name, txt)
        self.assertIn("Global electric car market: Market Research Brief".upper(), txt)

    def test_sample_is_labelled_illustrative(self):
        self.assertIn("ILLUSTRATIVE SAMPLE", to_txt(sample_report(is_sample=True)))
        self.assertNotIn("ILLUSTRATIVE SAMPLE", to_txt(sample_report(is_sample=False)))

    def test_no_stats_still_builds(self):
        report = sample_report(stats=[])
        self.assertIn("no sourced statistics", to_txt(report).lower())
        data, pages = build_pdf(report)
        self.assertTrue(data.startswith(b"%PDF"))

    def test_html_escapes_user_text(self):
        report = sample_report(extra_text={"exec_summary": "<script>alert(1)</script> & $5"})
        page = to_html(report)
        self.assertNotIn("<script>", page)
        self.assertIn("&lt;script&gt;", page)

    def test_filename(self):
        self.assertEqual(make_filename("Plant-based food!", "pdf", date(2026, 12, 6)),
                         "market-insights_plant-based-food_20261206.pdf")


class PdfTests(unittest.TestCase):
    def test_sample_pdf_is_valid_and_one_page(self):
        data, pages = build_pdf(sample_report())
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertTrue(data.rstrip().endswith(b"%%EOF"))
        self.assertEqual(pages, 1)
        self.assertEqual(count_pdf_pages(data), 1)

    def test_pdf_has_clickable_citation_links(self):
        data, _ = build_pdf(sample_report())
        # two table citations + one reference title/URL link
        self.assertGreaterEqual(data.count(IEA_URL.encode()), 3)
        self.assertIn(b"/URI", data)

    def test_pdf_text_content(self):
        try:
            from pypdf import PdfReader
        except ImportError:
            self.skipTest("pypdf not installed (optional)")
        import io
        data, _ = build_pdf(sample_report())
        text = "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(data)).pages)
        self.assertIn("more than 17 million cars", text)
        self.assertNotIn("ILLUSTRATIVE ONLY", text)

    def test_special_characters_do_not_crash(self):
        report = sample_report(extra_text={
            "topic": "Café & <Tea> market ₹ → \U0001F331",
            "exec_summary": "Uses curly “quotes”, an en dash – and Hindi नमस्ते.",
        })
        data, _ = build_pdf(report)
        self.assertTrue(data.startswith(b"%PDF"))

    def test_long_content_shrinks_or_flows_without_error(self):
        many = "\n".join(f"Finding number {i} with some descriptive words to fill space" for i in range(40))
        report = sample_report(extra_text={"trends": many, "opportunities": many, "challenges": many})
        data, pages = build_pdf(report)
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertGreaterEqual(pages, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
