# ReviewSense AI — Review Summariser & Response Assistant

A beginner-friendly Streamlit project that analyses uploaded hotel or restaurant reviews, groups them into themes, estimates sentiment, and prepares editable response drafts for human approval.

## Features
- Upload a CSV of public reviews
- Analyse sentiment (positive, neutral, negative)
- Group reviews into hospitality themes
- Dashboard charts for sentiment and theme mentions
- Search and filter individual reviews
- Edit, approve or reject response drafts
- Export analysis and approved drafts as CSV
- Includes 100 sample reviews for demonstration

## Requirements
- Python 3.10 or newer
- Internet connection for installing Python packages

## Run on Windows (PowerShell / PyCharm Terminal)

1. Open this project folder in PyCharm.
2. Install dependencies:

   ```powershell
   py -m pip install -r requirements.txt
   ```

3. Start the app:

   ```powershell
   streamlit run app.py
   ```

4. The website opens in your browser. If it does not, open the local URL printed in the terminal (usually `http://localhost:8501`).

## CSV format
Required column: `Review`

Optional columns: `Rating`, `Name`, `Date`, `Source`

The app also recognises common alternatives such as `Text`, `Comment`, `Feedback`, `Stars`, `Customer`, and `Platform`.

## Important notes
- The included sample data is fictional and intended only for testing/demo purposes.
- This starter version does not scrape websites or publish replies.
- Upload only reviews you are permitted to use.
- Sentiment/theme detection is automated and may be inaccurate. A human should verify the review and every response before using it.
- Response approval is maintained during the current app session. Download approved responses if you want to retain a record.
## Project Demonstration

[Watch ReviewSense AI Demo](https://drive.google.com/file/d/1EFXAtA5pNmuiFxldIVacwJUEv42bV64U/view?usp=drive_link)
[Watch ReviewSense AI Demo](https://drive.google.com/file/d/1oj9CXwu6AnkhQ1Cm_qD9X_6dXK_VKuwi/view?usp=drive_link)
