# Market Insights - Research Brief Generator

> *Turn research into insights. Make every finding count.*

A Streamlit web app that turns your research notes into a professional **one-page market research brief**, downloadable as **PDF** and **TXT**.

**Main principle: every number needs proof of where it came from.**
A figure appears in the report only when it has a source name and the original source URL. No paid APIs, no API keys, no internet connection needed to generate reports.

---

## Features

| Step | What you do |
|------|-------------|
| 1. Topic & summary | Enter the market/industry, research objective, executive summary, market overview |
| 2. Key findings | Add market trends, opportunities, challenges and a conclusion |
| 3. Statistics | Add figures with metric, value, unit, year, **source name**, **source URL** and publication date |
| 4. Brief & download | Live preview with clickable citations, then download PDF or TXT |

The generated brief contains: Title, Executive summary, Market overview, Key findings, Important statistics, Opportunities and challenges, Conclusion and References.

## How accuracy is protected

| Rule | How the app enforces it |
|------|-------------------------|
| Never invent statistics | The app contains no market data of its own. Every figure comes from you. |
| Never invent sources | The app never creates source names or URLs. Placeholder links such as `example.com` are rejected. |
| Every figure needs a source | A statistic without a source name **and** a valid URL gets a warning and is **excluded** from the PDF, TXT and preview until you add them. |
| Figures hidden in text | Numbers typed into the summary / findings / conclusion boxes are detected and block the brief, because free text cannot carry a citation. Move them into the Statistics step. (Plain years such as 2025 are allowed.) |
| No false "verified" claims | The app checks only that a link *looks* like a web address. It never opens the link, so it never says a figure is "verified". Statuses read *"source provided (not independently verified)"*. Only after **you** open the link and tick **I checked it** does the report say *"checked by the author"*. |
| Traceable | Each figure has a clickable `[n]` citation next to it (in the preview and the PDF) plus a References list with the full URL. |
| Honest sample data | The sample is labelled **ILLUSTRATIVE**, and the report carries the same label until you switch it off. |

**Example:** you enter *Market growth: 20% in 2025* with no source. The app warns you, asks for the source name and URL, and leaves the figure out of the report. Add the source and the report shows `20% (2025) [1]` with the citation.

### About the sample data

* The narrative text is illustrative and contains no numbers.
* Two statistics are real and come from the IEA *Global EV Outlook 2025* executive summary (electric car sales exceeded 17 million in 2024, a sales share of more than 20%). Open the link in the app to check it yourself:
  https://www.iea.org/reports/global-ev-outlook-2025/executive-summary
* A third figure ("20%") is made up, labelled **ILLUSTRATIVE ONLY**, and has no source on purpose, so you can watch the app exclude it.

## Project structure

```
market-insights/
├── app.py                 the Streamlit web page
├── factcheck.py           accuracy rules (source checks, number detection)
├── report_builder.py      builds the preview, TXT and PDF (ReportLab)
├── sample_data.py         illustrative demo content
├── theme.py               Botanical Editorial styling
├── requirements.txt       Python packages
├── README.md
├── .gitignore
├── .streamlit/
│   └── config.toml        theme colours
└── tests/
    └── test_core.py       automated tests
```

---

## Setup on Windows with PyCharm (step by step)

### 1. Install Python (once)
1. Download Python 3.10 or newer from <https://www.python.org/downloads/>.
2. In the installer, **tick "Add python.exe to PATH"** and also keep **"py launcher"** ticked, then click *Install Now*.
3. Open **PowerShell** and check: `py --version`

### 2. Open the project in PyCharm
1. Put the project files in a folder, for example `C:\Users\YourName\PycharmProjects\market-insights`.
   Keep the structure shown above: `app.py` must sit directly inside this folder, next to `requirements.txt`.
2. In PyCharm: **File > Open...** and choose the `market-insights` folder. (Or **File > New Project**, pick that folder with a *Virtualenv* environment, and copy the files in.)
3. If PyCharm asks to create a virtual environment from `requirements.txt`, click **OK**. Otherwise create one: **File > Settings > Project > Python Interpreter > Add Interpreter > Add Local Interpreter > Virtualenv Environment > OK**.

### 3. Install the packages
1. Open the terminal inside PyCharm: **View > Tool Windows > Terminal** (or press `Alt+F12`). It is PowerShell, and you should see `(.venv)` at the start of the line.
2. Run:
   ```powershell
   py -m pip install -r requirements.txt
   ```

### 4. Run the app
```powershell
py -m streamlit run app.py
```
Your browser opens at <http://localhost:8501>. If Streamlit asks for an email on the first run, just press **Enter**.
To stop the app, click the terminal and press `Ctrl+C`.

**Optional - run with PyCharm's green button:** *Run > Edit Configurations > + > Python*. Change the *Script path* drop-down to **Module name**, type `streamlit`, set *Parameters* to `run app.py`, set *Working directory* to the project folder, and click **OK**.

### 5. Run the automated tests (optional)
```powershell
py -m unittest discover -s tests -v
```
All tests should say `ok`.

---

## Two-minute demo script

| Time | What to do and say |
|------|--------------------|
| 0:00 | Show the home page. *"This turns research into a one-page brief, and every number must have a source."* |
| 0:15 | Click **Load illustrative sample**. Scroll through steps 1 and 2 quickly. |
| 0:35 | Open **3 · Statistics**. Point out the two sourced rows and the warning that the third ("20%", no source) is **excluded**. |
| 0:55 | In the **Add a statistic** form enter: Metric `Market growth`, Figure `20`, Unit `%`, Year `2025`, and **leave the source empty** > click *Add statistic*. Show the warning. |
| 1:15 | Open **4 · Brief & download**. Show the counters and the preview: only sourced figures appear, with clickable `[1]` citations. Click a citation to open the source. |
| 1:35 | Click **Download PDF**, open it (one page, clickable links), then click **Download TXT**. |
| 1:50 | Wrap up: *"No invented data, no fake sources, nothing called verified unless a person checked it."* |

## Using it with your own research

1. Click **Clear everything**.
2. Gather figures from real publications (government statistics, industry reports, company filings). Copy the **report title** and the **exact URL of the page** that contains the figure.
3. Enter the figure exactly as the source states it, with its unit and year.
4. Open the link, confirm the figure, and tick **I checked it**.
5. Switch off the *illustrative sample content* checkbox in step 4 (Clear everything does this for you).

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `py` is not recognised | Reinstall Python and tick *py launcher* and *Add to PATH*. Or use `python` instead of `py`. |
| `No module named streamlit` | Run `py -m pip install -r requirements.txt` in the same terminal that shows `(.venv)`. |
| `py -m streamlit` starts the wrong Python | Run `py -c "import sys; print(sys.executable)"` and check the path ends in `.venv\Scripts\python.exe`. |
| Port already in use | `py -m streamlit run app.py --server.port 8502` |
| PowerShell blocks `Activate.ps1` | PyCharm's terminal normally activates the environment itself. Otherwise run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. |
| Some characters show as `?` in the PDF | The PDF uses built-in fonts that support Western European characters. Everything still appears in the TXT file and on screen. |
| Brief "needs 2 pages" | Shorten the text. The PDF shrinks the text automatically, to a minimum, to stay on one A4 page. |

## Known limitations

* The app checks that a URL is **well-formed**; it does not open it or compare the page to your figure. Checking is your job, and the report says so.
* The number detector in text boxes finds digits and words such as *million*, *percent*, *billion*. It cannot catch every possible numeric claim (for example "doubled"), so read your text before sharing.
* Everything is held in the browser session. Download your brief before closing the tab.

## Tech

Python, Streamlit, Pandas and ReportLab. No API keys, no paid services.


## Offline research guide
The Research guide tab creates an editable, downloadable research outline. It is a rule-based template helper, not generative AI. It does not search the web, create statistics, or verify sources. The existing manual workflow and PDF export remain available without an API key.
## Project Demonstration

[Watch Research Brief Generator Demo](https://drive.google.com/file/d/1umCUQ1OFSi88DfjWEYDJ6ph12QZjH-s4/view?usp=drive_link)
