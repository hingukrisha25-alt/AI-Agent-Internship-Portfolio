"""
pdf_reader.py
Reads every PDF in the "documents" folder and cleans the text.

PDFs saved from a website contain a lot of clutter (menus, links, footers,
decorative text). This file removes it and groups what is left into small
"chunks". Each chunk remembers its PDF file name and page number.
"""

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

MAX_CHUNK_CHARS = 1100

MONTHS = {"jan", "feb", "mar", "apr", "may", "jun",
          "jul", "aug", "sep", "oct", "nov", "dec"}

# Links printed in brackets, for example "(https://...)". They may wrap over lines.
LINK_IN_BRACKETS = re.compile(
    r"\(\s*(?:https?\b|mailto:|www\.|/en/)(?:(?!\n[ \t]*\n)[^()]){0,250}\)", re.I)
# Links that were cut off and never got a closing bracket.
LOOSE_LINK = re.compile(r"\(?\s*(?:https?://|mailto:)\S*", re.I)

# Buttons and labels that carry no information.
BUTTON_TEXT = re.compile(
    r"^(view programme|details\s*:|view admission details|view programme details\s*:?|"
    r"watch on|programme finder|admission help|see all events|check our epic library|"
    r"\d+\s*/\s*\d+|our)$", re.I)
# These buttons usually mark the end of a section.
SECTION_END = re.compile(r"^(know more|read more|previous\s*next|previous|next)$", re.I)

MENU_ITEMS = ["industry connect", "student life", "home", "about", "programmes",
              "admission", "academics", "placements", "research", "iqac", "fra"]

# Link columns found in the website footer (removed only on pages that have a footer).
FOOTER_LINES = {
    "about", "history", "academic", "council", "academic council", "timeline",
    "institutes", "schools", "donate / give", "community", "outreach",
    "community outreach", "admissions", "explore", "student help", "quick links",
    "about student help quick links get in touch", "view all", "view",
}
LEGAL_TEXT = re.compile(r"(privacy policy|terms\s*&\s*conditions|disclaimer|@\s*20\d\d)", re.I)

PHONE = re.compile(r"\b\d{2,3}-\d{2}-\d{6,}\b|\b\d{8,10}\b")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
PINCODE = re.compile(r"\b[1-9]\d{2}\s?\d{3}\b")


@dataclass
class Chunk:
    source: str        # PDF file name
    page: int          # page number, starting from 1
    lines: list        # cleaned lines of text
    has_chart: bool = False

    @property
    def text(self):
        return "\n".join(self.lines)


def _is_letter_spaced(line):
    """True for decorative text such as 'L i b r a r y'."""
    tokens = line.split()
    return len(tokens) >= 4 and sum(len(t) == 1 for t in tokens) / len(tokens) >= 0.6


def _join_letters(line):
    words = re.split(r"\s{2,}", line.strip())
    return " ".join(w.replace(" ", "") for w in words)


def _is_menu_line(line):
    """True when a line is made only of two or more website menu items."""
    rest, found = line.lower(), 0
    for item in MENU_ITEMS:
        rest, count = re.subn(rf"\b{item}\b", " ", rest)
        found += count
    return found >= 2 and not rest.strip(" |>-")


def _basic_clean(raw):
    text = unicodedata.normalize("NFKC", raw)            # fixes joined letters like "ﬁ"
    text = re.sub(r"[-]", " ", text)         # icon characters
    text = LINK_IN_BRACKETS.sub(" ", text)
    text = re.sub(r"view admission details|know more", "\n\\g<0>\n", text, flags=re.I)
    return LOOSE_LINK.sub(" ", text)


def _merge_numbers_with_labels(lines):
    """
    Turns '7558' + 'T i t l e s' into '7558 Titles'.
    Also removes calendar badges ('24' + 'Oct'), because after PDF extraction
    we cannot know which notice each date belongs to.
    """
    result, i = [], 0
    while i < len(lines):
        line = lines[i].strip()
        following = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if re.fullmatch(r"\d{1,2}", line) and following.lower() in MONTHS:
            i += 2
            continue
        if re.fullmatch(r"\d+", line) and _is_letter_spaced(following):
            labels, j = [], i + 1
            while j < len(lines) and _is_letter_spaced(lines[j].strip()):
                labels.append(_join_letters(lines[j]))
                j += 1
            result.append(f"{line} {' '.join(labels)}")
            i = j
            continue
        result.append(_join_letters(line) if _is_letter_spaced(line) else line)
        i += 1
    return result


def _should_join(previous, line):
    """Decides whether 'line' is the continuation of a wrapped sentence."""
    if "@" in line or "@" in previous:
        return False
    if re.search(r"(,|&|–|-|\band|\bof|\bin|\bthe|\bfor|\bto)$", previous, re.I):
        return True
    if line[0].islower():
        return True
    if (len(previous) >= 60 and len(previous.split()) >= 9 and "|" not in previous
            and not re.search(r"[.!?:)]$", previous)):
        return True
    single_words = all(re.fullmatch(r"[A-Z][a-z]+", w) for w in (previous, line))
    return single_words


def clean_page(raw, repeated_lines=frozenset()):
    """Returns a list of sections; every section is a list of clean lines."""
    lines = _merge_numbers_with_labels(_basic_clean(raw).split("\n"))
    has_footer = any(LEGAL_TEXT.search(l) for l in lines)
    sections, current = [], []

    def close_section():
        if current:
            sections.append(current.copy())
            current.clear()

    for line in lines:
        line = re.sub(r"\s+", " ", line).strip()
        if not line:
            continue
        low = line.lower()
        # Decorative headings such as "OUR LIBRARY//" and broken fragments
        if "//" in line or re.fullmatch(r"[\w ]*\w \)", line) and _looks_broken(line):
            close_section()
            continue
        if SECTION_END.match(line):
            close_section()
            continue
        if BUTTON_TEXT.match(line) or _is_menu_line(line) or low in repeated_lines:
            continue
        if has_footer and (low in FOOTER_LINES or LEGAL_TEXT.search(line)):
            continue
        # Leftover ends of links, for example "support)" or "_accreditation)"
        if line.endswith(")") and "(" not in line and " " not in line:
            continue
        if not any(c.isalpha() for c in line):
            if PHONE.search(line) or (current and current[-1].endswith("–")):
                pass                      # keep phone numbers and pin codes
            else:
                close_section()           # chart axis numbers, slide numbers, etc.
                continue
        if current and line == current[-1]:
            continue
        if current and _should_join(current[-1], line):
            glue = "" if current[-1].endswith("-") else " "
            current[-1] += glue + line
        else:
            current.append(line)
    close_section()
    return sections


def _looks_broken(line):
    tokens = line.split()
    return sum(len(t) <= 2 for t in tokens) / len(tokens) >= 0.7


def _page_has_chart(raw):
    """Many lines containing only numbers usually means the page holds a graph."""
    numeric = [l for l in raw.split("\n") if re.fullmatch(r"[\d\s%]+", l.strip() or "x")]
    return len(numeric) >= 15


def _split_long(lines):
    part, size = [], 0
    for line in lines:
        if part and size + len(line) > MAX_CHUNK_CHARS:
            yield part
            part, size = [], 0
        part.append(line)
        size += len(line)
    if part:
        yield part


def read_pdf(path):
    """Reads one PDF. Returns (chunks, warnings). Never crashes the app."""
    path = Path(path)
    try:
        reader = PdfReader(path)
        if reader.is_encrypted and not reader.decrypt(""):
            return [], [f"{path.name} is password protected, so it was skipped."]
        pages = [page.extract_text() or "" for page in reader.pages]
    except Exception as error:   # damaged or unsupported files
        return [], [f"{path.name} could not be read ({type(error).__name__})."]

    # Lines repeated on most pages are headers or footers.
    repeated = frozenset()
    if len(pages) >= 4:
        counts = Counter()
        for raw in pages:
            counts.update({re.sub(r"\s+", " ", l).strip().lower()
                           for l in _basic_clean(raw).split("\n") if len(l.strip()) > 3})
        repeated = frozenset(l for l, n in counts.items() if n >= 0.6 * len(pages))

    chunks, warnings = [], []
    for number, raw in enumerate(pages, start=1):
        chart = _page_has_chart(raw)
        for section in clean_page(raw, repeated):
            for lines in _split_long(section):
                if len(" ".join(lines).split()) >= 3:     # ignore tiny leftovers
                    chunks.append(Chunk(path.name, number, list(lines), chart))

    if not any(p.strip() for p in pages):
        warnings.append(f"{path.name} has no selectable text. It may be a scanned "
                        "image, which needs OCR before the chatbot can read it.")
    elif not chunks:
        warnings.append(f"No useful text was found in {path.name}.")
    return chunks, warnings


def list_pdfs(folder):
    folder = Path(folder)
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")


def load_documents(folder):
    """Reads all PDFs in a folder. Returns (chunks, loaded_file_names, warnings)."""
    folder = Path(folder)
    if not folder.is_dir():
        return [], [], [f"The folder '{folder.name}' was not found. Create it next to app.py."]
    files = list_pdfs(folder)
    if not files:
        return [], [], [f"No PDF files were found in the '{folder.name}' folder."]
    chunks, loaded, warnings = [], [], []
    for path in files:
        new_chunks, new_warnings = read_pdf(path)
        chunks += new_chunks
        warnings += new_warnings
        if new_chunks:
            loaded.append(path.name)
    return chunks, loaded, warnings
