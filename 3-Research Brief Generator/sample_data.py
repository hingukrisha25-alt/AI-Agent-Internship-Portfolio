"""sample_data.py - the demo content behind the "Load illustrative sample" button.

HONESTY NOTES
  * The narrative text below was written for demonstration only. It is
    ILLUSTRATIVE and is not researched. It deliberately contains no numbers.
  * Rows 1 and 2 of the statistics are real: both come from the IEA Global EV
    Outlook 2025 executive summary, which says electric car sales exceeded
    17 million in 2024, with a sales share of more than 20%. Open the link to
    check it yourself.
  * Row 3 is a made-up figure with NO source. It is labelled illustrative and is
    here on purpose so you can see the app warn about it and exclude it from the
    report. Add a real source name and URL and it will appear in the report.
"""

SAMPLE_NOTICE = (
    "ILLUSTRATIVE SAMPLE: the narrative text was written for demonstration only "
    "and is not researched. Figures appear only with the source shown next to them."
)

# Keys match the session-state keys used in app.py.
SAMPLE_TEXT = {
    "topic": "Global electric car market",
    "objective": (
        "Understand how the global electric car market is developing and where "
        "the main opportunities and challenges lie."
    ),
    "author": "",
    "exec_summary": (
        "This illustrative brief shows how Market Insights turns research notes "
        "into a one-page report. It outlines the global electric car market, "
        "lists trends, opportunities and challenges, and attaches a traceable "
        "source to every figure."
    ),
    "overview": (
        "Electric cars have moved from a niche product towards the mainstream in "
        "several large markets. Growth depends on vehicle prices, charging access "
        "and government policy."
    ),
    "trends": (
        "Electric cars are taking a growing share of new car sales\n"
        "Manufacturers are widening the range of electric models on offer\n"
        "Battery and charging technology continue to improve"
    ),
    "opportunities": (
        "Expanding public charging networks\n"
        "Growing demand for affordable electric models\n"
        "Services around batteries, such as recycling and second-life use"
    ),
    "challenges": (
        "Upfront vehicle price compared with petrol cars\n"
        "Uneven charging availability between regions\n"
        "Dependence on battery supply chains and raw materials"
    ),
    "conclusion": (
        "Electric cars are an established and growing part of the car market. "
        "Any further figures in this brief should be added only together with "
        "their source."
    ),
}

_IEA_NAME = "IEA, Global EV Outlook 2025 - Executive summary"
_IEA_URL = "https://www.iea.org/reports/global-ev-outlook-2025/executive-summary"

SAMPLE_STATISTICS = [
    {
        "Metric": "Global electric car sales",
        "Figure": "more than 17",
        "Unit": "million cars",
        "Year": "2024",
        "Source name": _IEA_NAME,
        "Source URL": _IEA_URL,
        "Publication date": "May 2025",
        "I checked it": False,
    },
    {
        "Metric": "Electric share of global car sales",
        "Figure": "more than 20",
        "Unit": "%",
        "Year": "2024",
        "Source name": _IEA_NAME,
        "Source URL": _IEA_URL,
        "Publication date": "May 2025",
        "I checked it": False,
    },
    {
        "Metric": "ILLUSTRATIVE ONLY - example market growth (not real data)",
        "Figure": "20",
        "Unit": "%",
        "Year": "2025",
        "Source name": "",
        "Source URL": "",
        "Publication date": "",
        "I checked it": False,
    },
]
