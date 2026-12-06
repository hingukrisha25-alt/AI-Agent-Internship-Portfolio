"""factcheck.py - the accuracy rules of Market Insights.

This file has NO Streamlit code, so it is easy to read and to test.

The main principle of the project:  every number needs proof of where it came from.

What this module does:
  * defines a Statistic (a figure plus its source details)
  * decides whether a statistic may appear in the final report
  * scans free text for numbers that have no source attached

What this module does NOT do:
  * it never opens a URL and never says a source is "verified".
    A well-formed link only means the link LOOKS like a web address.
    Only the person using the app can open the link and confirm the figure.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Tuple
from urllib.parse import urlparse

# Column names used by the statistics table in the app (and by the tests).
COLUMNS = [
    "Metric",
    "Figure",
    "Unit",
    "Year",
    "Source name",
    "Source URL",
    "Publication date",
    "I checked it",
]
COL_CHECKED = COLUMNS[-1]

# Addresses that are placeholders, not real sources.
PLACEHOLDER_HOSTS = (
    "example.com",
    "example.org",
    "example.net",
    "localhost",
    "yourlink.com",
    "yoursite.com",
    "website.com",
)

STATUS_INCLUDED = "Included - source provided (not independently verified)"
STATUS_INCLUDED_CHECKED = "Included - source provided, checked by you"
STATUS_NO_SOURCE = "Excluded - no source"
STATUS_INCOMPLETE = "Excluded - incomplete"


# --------------------------------------------------------------------------
# Small helpers for cleaning values that come out of a table
# --------------------------------------------------------------------------
def clean_text(value: Any) -> str:
    """Turn any table value (None, NaN, 2024.0, '  text ') into tidy text."""
    if value is None:
        return ""
    if isinstance(value, float):
        if value != value:  # NaN
            return ""
        if value.is_integer():
            return str(int(value))
    if not isinstance(value, str) and str(value) in ("nan", "NaN", "None", "<NA>", "NaT"):
        return ""
    return " ".join(str(value).split())


def as_bool(value: Any) -> bool:
    """Turn a checkbox value (True, False, NaN, None, 'true') into a real bool."""
    if value is None:
        return False
    if isinstance(value, str):
        return value.strip().lower() in ("true", "yes", "y", "1")
    try:
        if value != value:  # NaN
            return False
    except Exception:
        pass
    return bool(value)


# --------------------------------------------------------------------------
# Statistics
# --------------------------------------------------------------------------
@dataclass
class Statistic:
    """One figure and the source that supports it."""

    metric: str = ""
    value: str = ""
    unit: str = ""
    year: str = ""
    source_name: str = ""
    source_url: str = ""
    published: str = ""
    checked_by_author: bool = False
    ref_no: Optional[int] = None  # filled in when the report is built

    def is_blank(self) -> bool:
        return not any(
            [self.metric, self.value, self.unit, self.year,
             self.source_name, self.source_url, self.published]
        )

    @property
    def figure_text(self) -> str:
        """The figure and its unit written together, e.g. '20%' or '17 million cars'."""
        if not self.value:
            return ""
        if not self.unit:
            return self.value
        if self.unit.startswith("%"):
            return f"{self.value}{self.unit}"
        return f"{self.value} {self.unit}"


@dataclass
class StatCheck:
    """The result of checking one statistic."""

    row: int
    statistic: Statistic
    included: bool
    status: str
    problems: List[str]   # reasons the figure is excluded (blocking)
    warnings: List[str]   # advice that does not block the figure


def stats_from_records(records: Iterable[Dict[str, Any]]) -> List[Statistic]:
    """Convert table rows (a list of dicts) into Statistic objects."""
    result = []
    for r in records:
        result.append(
            Statistic(
                metric=clean_text(r.get("Metric")),
                value=clean_text(r.get("Figure")),
                unit=clean_text(r.get("Unit")),
                year=clean_text(r.get("Year")),
                source_name=clean_text(r.get("Source name")),
                source_url=clean_text(r.get("Source URL")),
                published=clean_text(r.get("Publication date")),
                checked_by_author=as_bool(r.get(COL_CHECKED)),
            )
        )
    return result


def check_url(url: str) -> Tuple[bool, str]:
    """Check that a link LOOKS like a real web address.

    This only checks the format. It does not open the link, so a link that
    passes is NOT proof that the source exists or supports the figure.
    """
    url = clean_text(url)
    if not url:
        return False, "Add the original source URL."
    if " " in url:
        return False, "The URL contains spaces - paste the full link without spaces."
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
    except ValueError:
        return False, "The URL is not a valid web address."
    if parsed.scheme not in ("http", "https"):
        return False, "The URL must start with http:// or https://"
    if not host or "." not in host:
        return False, "The URL does not look like a real web address."
    for placeholder in PLACEHOLDER_HOSTS:
        if host == placeholder or host.endswith("." + placeholder):
            return False, "This is a placeholder address, not a real source. Paste the original link."
    return True, ""


def check_statistic(stat: Statistic, row: int = 0) -> StatCheck:
    """Decide whether one statistic may appear in the final report."""
    problems: List[str] = []
    warnings: List[str] = []

    has_name = bool(stat.source_name)
    has_url = bool(stat.source_url)

    if not stat.metric:
        problems.append("Say what the figure measures.")
    if not stat.value:
        problems.append("Add the figure itself.")
    if not has_name:
        problems.append("Add the source name (for example the report or organisation).")
    url_ok, url_message = check_url(stat.source_url)
    if not url_ok:
        problems.append(url_message)

    if not stat.year:
        warnings.append("No year given - add the year the figure refers to.")
    if not stat.unit:
        warnings.append("No unit given (fine for a plain count).")

    included = not problems
    if included:
        status = STATUS_INCLUDED_CHECKED if stat.checked_by_author else STATUS_INCLUDED
    elif not has_name and not has_url:
        status = STATUS_NO_SOURCE
    else:
        status = STATUS_INCOMPLETE

    return StatCheck(row, stat, included, status, problems, warnings)


def check_all(stats: Iterable[Statistic]) -> List[StatCheck]:
    """Check every non-empty row. Row numbers start at 1 and count empty rows too."""
    checks = []
    for number, stat in enumerate(stats, start=1):
        if stat.is_blank():
            continue
        checks.append(check_statistic(stat, row=number))
    return checks


# --------------------------------------------------------------------------
# Numbers hidden in free text
# --------------------------------------------------------------------------
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?\s*%?")
_NUMBER_WORDS = re.compile(
    r"\b(?:percent|per cent|million|billion|trillion|lakh|crore)\b", re.IGNORECASE
)
_YEAR = re.compile(r"(?:19|20)\d\d")


def find_unsourced_figures(text: str) -> List[str]:
    """Find numbers in free text. Plain years (like 2024) are allowed.

    Free text cannot carry a citation, so any figure found here must be moved
    into the Statistics table, where it gets a source.
    Limits: this finds digits and common number words only.
    """
    found: List[str] = []
    for match in _NUMBER.finditer(text or ""):
        token = match.group().strip()
        digits = token.rstrip("%").strip().replace(",", "")
        if _YEAR.fullmatch(digits) and not token.endswith("%"):
            continue
        found.append(token)
    for match in _NUMBER_WORDS.finditer(text or ""):
        found.append(match.group())
    seen = set()
    unique = []
    for item in found:
        if item.lower() not in seen:
            seen.add(item.lower())
            unique.append(item)
    return unique
