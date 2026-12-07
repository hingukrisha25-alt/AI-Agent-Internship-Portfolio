# SmartSheet Agent - Spreadsheet Monitoring & Workflow Automation

A small rule-based workflow agent that checks a task spreadsheet, flags problem rows
and writes a status report. Built for a college AI Agent internship portfolio.

## Project overview

Upload a CSV or Excel file. The agent reads it, validates every record, categorises
each exception by type and severity, produces a report in simple English and offers
the results for download. It runs locally and needs no API key or paid service.

## Problem statement

Teams often track work in spreadsheets. Missing names, duplicate IDs, wrong dates and
overdue tasks are easy to overlook, and checking them by hand is slow and unreliable.

## Objectives

- Detect errors, missing information and exceptions automatically.
- Clearly separate critical errors from warnings.
- Produce structured output and an accurate status report.
- Handle bad input with helpful messages instead of crashing.
- Never change the original spreadsheet.

## Technologies used

| Tool | Purpose |
|---|---|
| Python 3.13 | Programming language |
| Streamlit | Web interface |
| Pandas | Table processing |
| OpenPyXL | Reading and writing Excel files |
| datetime (built in) | Date checks |
| ReportLab | PDF report |

## How the agent works

**Upload Spreadsheet → Read Data → Validate Records → Detect Exceptions →
Categorize Issues → Generate Status Report → Download Results**

| Step | What happens | Code |
|---|---|---|
| Upload Spreadsheet | User picks a file | `app.py` |
| Read Data | File is read as text; columns are checked | `load_spreadsheet` |
| Validate Records | Each row is tested against the rules | `check_record` |
| Detect Exceptions | Duplicates are found across rows | `analyze` |
| Categorize Issues | Each problem gets a type and severity | `SEVERITY` |
| Generate Status Report | Counts, health, priorities, actions | `report_generator.py` |
| Download Results | Excel, CSV, TXT, PDF | `app.py` |

**About the word "agent":** it uses tools (file readers, validators, report writers)
in a fixed workflow. Decisions come from Python rules, not machine learning or a
language model.

## Exception detection rules

| Exception | Severity | Rule |
|---|---|---|
| Missing Task ID | Critical Error | Task_ID is empty |
| Duplicate Task ID | Critical Error | Same ID on more than one row (every such row is flagged) |
| Missing Task Name | Critical Error | Task_Name is empty |
| Missing Assigned Person | Warning | Assigned_To is empty |
| Missing Due Date | Critical Error | Due_Date is empty |
| Invalid Date Format | Critical Error | Start or due date is not a real date in an accepted format |
| Overdue Task | Critical Error | Due date is before today and status is not Completed |
| Invalid Status | Critical Error | Empty, or not Not Started / In Progress / Completed / On Hold |
| Invalid Priority | Warning | Empty, or not Low / Medium / High / Critical |
| Progress Out of Range | Critical Error | Below 0 or above 100 |
| Completed Below 100% | Warning | Completed but progress under 100 |
| Not Started With Progress | Warning | Not Started but progress above 0 |

Extra checks:

| Exception | Severity | Rule |
|---|---|---|
| Invalid Progress Value | Critical Error | Progress is not a number |
| Due Date Before Start Date | Critical Error | Dates are in the wrong order |
| Missing Start Date | Warning | Start_Date is empty |
| Missing Progress | Warning | Progress_Percentage is empty |
| Duplicate Record | Warning | Every column matches another row |

- Accepted dates: `YYYY-MM-DD`, `DD-MM-YYYY`, `DD/MM/YYYY`, or Excel date cells.
  American `MM/DD/YYYY` is **not** supported: `05/06/2026` means 5 June.
- Capital letters and extra spaces in status and priority are ignored.
- A task due today is not overdue.
- A **valid record** has no errors and no warnings.
- One row can have several exceptions.

**Health rating:** Excellent (no exceptions), Good (warnings only), Needs Attention
(up to 20% of rows have a critical error), Poor (more than 20%).

## Project structure

    SmartSheet_Agent/
    ├── app.py                  web dashboard
    ├── analyzer.py             file loading and validation rules
    ├── report_generator.py     report and download files
    ├── sample_data.csv         30 sample records
    ├── requirements.txt        libraries
    ├── README.md               this file
    ├── .gitignore              files Git should skip
    ├── .streamlit/
    │   └── config.toml         light theme colours
    ├── screenshots/
    │   └── README.txt          put your screenshots here
    └── tests/
        ├── test_analyzer.py    automatic tests
        └── test_data.csv       small test dataset (15 records)

## Installation (Windows, PyCharm, PowerShell)

### Step 1: Install the programs
Install Python 3.13 from https://www.python.org/downloads/ and PyCharm from
https://www.jetbrains.com/pycharm/.

### Step 2: Open the project
Easiest: right-click `SmartSheet_Agent.zip`, choose **Extract All**, then in PyCharm
choose **File > Open** and select the `SmartSheet_Agent` folder that contains `app.py`.

To create it by hand: **File > New Project**, name it `SmartSheet_Agent`. Right-click
the project folder, choose **New > File**, type the file name and paste the code.
For files inside folders, type the path, for example `tests/test_analyzer.py` or
`.streamlit/config.toml`.

### Step 3: Create a virtual environment
**File > Settings > Project > Python Interpreter > Add Interpreter > Add Local
Interpreter**, choose a new **Virtualenv** with Python 3.13. Menu wording can differ
slightly between PyCharm versions.

### Step 4: Install the libraries
Open **View > Tool Windows > Terminal** (close and reopen it after Step 3) and run:

```powershell
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
```

### Step 5: Run the website

```powershell
py -m streamlit run app.py
```

Your browser should open **http://localhost:8501**. If it does not, type that address
into Chrome or Edge. Press `Ctrl+C` in the terminal to stop. If Streamlit asks for an
email address, press Enter.

Run it with that command, not with PyCharm's green Run button.

### Without PyCharm (plain PowerShell)

```powershell
cd "C:\path\to\SmartSheet_Agent"
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## Try it with the sample spreadsheet

1. Run the website.
2. Click **Browse files** (or **Upload**) and choose `sample_data.csv`.
3. Check the dashboard. On **5 December 2026** the expected result is:

| Total records | Valid | Total exceptions | Critical errors | Warnings |
|---|---|---|---|---|
| 30 | 14 | 16 | 12 | 4 |

   Overdue results depend on today's date. From 16 March 2027 onwards, more sample
   tasks will become overdue.
4. In **Exception Analysis**, filter by severity or type.
5. Read the **Status Report** and try all four download buttons.

To test Excel, open the sample in Excel, use **Save As > Excel Workbook (.xlsx)** and
upload that. Excel may reformat dates when it opens a CSV.

To test error handling, upload a `.txt` file, an empty `.csv`, or a copy of the sample
with the `Status` column deleted.

## Testing instructions

```powershell
py -m unittest discover -s tests -v
```

The last line should be `OK`. The tests use a fixed date (5 December 2026), so they
give the same result on any day. `tests/test_data.csv` has one good record and several
deliberately broken ones. Tests cover loading, missing values, duplicates, overdue
tasks, status, priority, progress, summaries, downloads and bad files.

## Common errors

| Error | Fix |
|---|---|
| `py` is not recognized | Reinstall Python from python.org and restart PyCharm |
| `No module named streamlit` (or pandas) | Run `py -m pip install -r requirements.txt` in the same terminal |
| `File does not exist: app.py` / cannot open requirements.txt | `cd` into the folder containing `app.py` |
| Port 8501 is already in use | `py -m streamlit run app.py --server.port 8502` |
| Installation fails | Check your internet connection and upgrade pip |
| Missing required columns | Use the exact column names from the sample |
| Permission denied while saving a download | Close the file in Excel first |
| Warning about running without `streamlit run` | Use the command in Step 5 |

## Screenshots

Run the app, press `Windows + Shift + S`, and save these into `screenshots/`:
`dashboard.png`, `exceptions.png`, `report.png`. Then add these lines here:

```markdown
![Dashboard](screenshots/dashboard.png)
![Exception analysis](screenshots/exceptions.png)
![Status report](screenshots/report.png)
```

## Limitations

- Only the first sheet of an Excel workbook is analysed.
- `.xls` files must be saved as `.xlsx`.
- Excel formulas are read from their last saved value.
- The downloaded Excel file is a new copy; original formatting is not kept and values
  are stored as text.
- The PDF font shows Western European characters only; others (for example Devanagari)
  appear as `?`. TXT, CSV and Excel keep them.
- The agent reports problems but does not correct them.
- It runs when a file is uploaded; it does not watch a file continuously.

## Future improvements

- Scheduled checks of a shared folder.
- Email reminders for overdue tasks.
- Custom rules editable from the interface.
- Charts and history comparison between uploads.
- Choosing which Excel sheet to analyse.
## Project Demonstration

[Watch SmartSheet -Agent Demo](https://drive.google.com/file/d/1ofHIgdYp8ikvSMnhID04ORKj2ET8QPHF/view?usp=drive_link)
