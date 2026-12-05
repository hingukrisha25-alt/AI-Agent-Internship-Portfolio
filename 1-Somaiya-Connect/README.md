# KJSIT Guideline - AI Campus Assistant

A college FAQ chatbot for K J Somaiya Institute of Technology. It answers **only**
from the PDF files in the `documents` folder and shows the file name and page number.
It runs on your own laptop: no API key, no paid service.

> Student internship portfolio project. Not an official college website.

## 1. What it can answer with the included PDFs

| Topic | Where | Answerable? |
|---|---|---|
| UG, PG and PhD programmes, intake | main PDF, page 2 | Yes |
| About / founder / Somaiya Vidyavihar | main PDF, page 1 | Yes |
| Notice titles (many are cut off in the PDF) | main PDF, page 1 | Titles only |
| Library figures | main PDF, page 5 | Yes |
| Address, phone, email | main PDF page 6, faq.pdf page 2 | Yes |
| Examination topics (ATKT, SGPI, CGPI...) | faq.pdf, page 1 | **Headings only** |
| Placement and result charts | main PDF, page 3 | **No** - charts are not read |
| Fees, attendance, hostel, exam dates, eligibility | - | **No** - not in the PDFs |

`faq.pdf` was saved while its questions were closed, so it contains no answers.
To fix this, open the FAQ web page, click every `+` and sub-question so the answers
are visible, press Ctrl+P, choose **Save as PDF**, and check that the answers appear
in the new file. If the browser only lets one answer stay open, copy the answers into
a Word document and export that as PDF.

## 2. Folder structure

    kjsit-guideline/
    |-- app.py                 the website (Streamlit)
    |-- chatbot.py             question understanding and search
    |-- pdf_reader.py          reads and cleans the PDFs
    |-- requirements.txt       libraries to install
    |-- README.md              this guide
    |-- .streamlit/config.toml light theme settings
    |-- assets/                put logo.png here (optional)
    |-- documents/             your college PDFs
    |   |-- K_J_Somaiya_Institute_of_Technology.pdf
    |   |-- faq.pdf
    |-- tests/test_chatbot.py  automatic tests

The easiest way is to extract the zip file. If you create the files by hand, create
each one at exactly the place shown above. `.streamlit` starts with a dot.

## 3. Install and run on Windows

1. Install **Python 3.13** from https://www.python.org/downloads/ and tick
   **Add python.exe to PATH** if the installer offers it.
2. Extract the zip, open the `kjsit-guideline` folder (the one containing `app.py`),
   click the address bar, type `powershell` and press Enter.
3. Run these commands one at a time:

```powershell
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The website opens at http://localhost:8501. Press `Ctrl+C` in PowerShell to stop it.
Internet is needed only for installing. Next time, run just the last command.

These commands call the project's own Python directly, so you do not need to
"activate" the environment or change PowerShell security settings.

### Common problems

| Problem | Solution |
|---|---|
| `py` is not recognised | Reinstall Python, then open a new PowerShell window |
| `requirements.txt` not found | You are in the wrong folder. Use `cd "full\path\to\kjsit-guideline"` |
| Streamlit asks for an email | Just press Enter |
| Port 8501 is busy | Add `--server.port 8502` to the run command |

## 4. Add your own PDFs

1. Copy the PDF files into `documents`.
2. Refresh the browser page. New, changed and removed files are detected.
3. Open **Documents loaded** on the page to check the file is listed.

Tips: the text in the PDF must be selectable (scanned photos need OCR first).
PDFs made from Word give much cleaner results than printed web pages. Remove old
versions so students do not get outdated information.

If students use a word your PDF does not, add it to `SYNONYMS` in `chatbot.py`:

```python
"mess": "mess canteen",     # question word -> words to look for in the PDFs
```

## 5. How it avoids made-up answers

1. It never writes new facts. It shows text copied from the PDF (tidied: links and
   menus removed, wrapped lines joined).
2. Every important word in your question must be supported by the same section.
3. Fee questions need an amount in the text, "when" questions need a date, and
   "what is ATKT / how is CGPI calculated" need real sentences, not just headings.
4. Otherwise it says: "Sorry, I don't have this information in my college documents."

**Limitations:** this is keyword search, not a human-like AI. It may refuse a question
that is worded unusually. It may show a whole section when you asked about one line.
No search method is perfect, so check the source page for important decisions.
It understands English only. Calendar dates beside website notices are removed
because PDF extraction cannot reliably match each date to its notice.

## 6. Testing

### Automatic tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

A line saying `invalid pdf header` is expected: one test uses a broken PDF on purpose.
If you replace the two original PDFs, the content tests are skipped; update the
questions in `tests/test_chatbot.py` for your files.

### Manual test questions

| Check | Question | Expected |
|---|---|---|
| Correct answer | What courses are offered? | Programme list, main PDF p.2 |
| Correct answer | How many books are in the library? | Library figures, p.5 |
| Different wording | list of branches | Same programme list |
| Different wording | Where is the college located? / What is the address of KJSIT? | Address, p.6 |
| Spelling mistake | tell me about the libary | Library section |
| Headings only | Where can I find examination information? | Topic list, faq.pdf p.1 |
| Not explained | What is ATKT? | Sorry... plus related page |
| Not covered | Is there a hostel? | Sorry... |
| Not covered | What is the fee for computer engineering? | Sorry... |
| Chart | How many students were placed? | Sorry... chart not read |
| Unrelated | Who won the cricket world cup? | Sorry... |
| Multiple topics | What courses are offered and what is the hostel fee? | One answer, one Sorry |
| Multiple topics | library and contact details | Two answers |
| Greeting | hello | Friendly greeting |

### Missing PDF test

1. Move both PDFs out of `documents` and refresh: a red message appears.
2. Rename the `documents` folder and refresh: it reports the folder is missing.
3. Put a text file renamed to `broken.pdf` inside: a warning appears, no crash.
4. Restore everything and refresh.

## 7. Add the college logo

Save an image as `assets/logo.png` and refresh. Use the official logo only if you
have permission.
