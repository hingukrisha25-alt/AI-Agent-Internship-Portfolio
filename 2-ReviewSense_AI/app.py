import io
import re
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

st.set_page_config(
    page_title="ReviewSense AI",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Styling ----------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp { background: #f5f7fb; }
    [data-testid="stSidebar"] { background: #101c2c; }
    [data-testid="stSidebar"] * { color: #edf3fb !important; }
    .hero {
        background: linear-gradient(115deg, #14283e 0%, #1b4960 58%, #237b78 100%);
        padding: 30px 34px; border-radius: 20px; color: white; margin-bottom: 22px;
        box-shadow: 0 12px 30px rgba(22,48,69,.12);
    }
    .hero h1 { font-family: 'Manrope', sans-serif; font-size: 2.15rem; margin: 0; color: white; }
    .hero p { color: #d5e8ee; margin: 8px 0 0 0; font-size: 1rem; }
    .metric-card {
        background: white; border: 1px solid #e8edf4; border-radius: 16px;
        padding: 18px 20px; box-shadow: 0 5px 18px rgba(25,45,70,.04);
    }
    .metric-label { color: #718096; font-size: .82rem; font-weight: 600; }
    .metric-value { color: #172b42; font-size: 1.8rem; font-weight: 800; font-family: 'Manrope'; }
    .metric-note { color: #8492a6; font-size: .76rem; }
    .section-title { font-family: 'Manrope'; color: #172b42; font-size: 1.15rem; font-weight: 800; margin: 8px 0 12px; }
    .small-muted { color: #8290a3; font-size: .82rem; }
    div.stButton > button { border-radius: 10px; font-weight: 650; }
    .stDownloadButton > button { border-radius: 10px; }
    [data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; }
</style>
""", unsafe_allow_html=True)

THEMES = {
    "Food & Drinks": ["food", "meal", "dish", "taste", "tasty", "flavour", "flavor", "menu", "breakfast", "lunch", "dinner", "coffee", "drink", "dessert", "portion", "fresh", "spicy", "bland", "cold", "hot"],
    "Staff & Hospitality": ["staff", "team", "waiter", "waitress", "manager", "friendly", "polite", "rude", "welcoming", "attentive", "helpful", "behaviour", "behavior", "host"],
    "Service Speed": ["wait", "slow", "quick", "fast", "delay", "service", "long time", "prompt", "served", "queue", "reservation"],
    "Cleanliness": ["clean", "dirty", "hygiene", "hygienic", "bathroom", "toilet", "table", "smell", "tidy", "neat", "sanitary"],
    "Ambience & Comfort": ["ambience", "ambiance", "atmosphere", "music", "noise", "noisy", "quiet", "decor", "comfortable", "seating", "view", "lighting", "crowded"],
    "Value & Pricing": ["price", "expensive", "cheap", "value", "cost", "bill", "overpriced", "affordable", "worth", "charge", "discount"],
    "Rooms & Facilities": ["room", "bed", "wifi", "wi-fi", "air conditioning", "ac", "shower", "pool", "facility", "facilities", "parking", "check-in", "check in"],
}

POSITIVE = {
    "Food & Drinks": "Thank you for the lovely feedback about our food and drinks. We’re delighted you enjoyed them!",
    "Staff & Hospitality": "Thank you for recognising our team. We’ll be sure to share your kind words with them.",
    "Service Speed": "We’re glad our team could serve you promptly. Thank you for noticing!",
    "Cleanliness": "Thank you for appreciating our cleanliness standards. We work hard to keep the space welcoming.",
    "Ambience & Comfort": "We’re happy you enjoyed the atmosphere. Thank you for spending time with us!",
    "Value & Pricing": "Thank you for your feedback on value. We’re glad you felt your experience was worthwhile.",
    "Rooms & Facilities": "We’re pleased you enjoyed the room and facilities. Thank you for sharing your experience!",
}
NEGATIVE = {
    "Food & Drinks": "We’re sorry the food and drinks did not meet your expectations. We appreciate you bringing this to our attention and will share it with our team.",
    "Staff & Hospitality": "We’re sorry that your interaction with our team fell short. This is not the experience we aim to provide, and we’ll review your feedback with the team.",
    "Service Speed": "We apologise for the delay you experienced. Thank you for your patience and for helping us identify where we need to improve.",
    "Cleanliness": "We’re sorry that cleanliness was not up to the standard you expected. We take this feedback seriously and will follow up with our team.",
    "Ambience & Comfort": "We’re sorry the atmosphere or comfort did not meet your expectations. Thank you for letting us know so we can look into it.",
    "Value & Pricing": "We’re sorry you were disappointed with the value. We appreciate your feedback and will review it as we continue improving.",
    "Rooms & Facilities": "We’re sorry the room or facilities did not meet your expectations. Thank you for bringing this to our attention.",
}

analyzer = SentimentIntensityAnalyzer()

def detect_sentiment(text, rating=None):
    score = analyzer.polarity_scores(str(text))["compound"]
    if rating is not None and pd.notna(rating):
        try:
            r = float(rating)
            # Combine text tone and rating to reduce misleading classifications.
            if r >= 4 and score > -0.25:
                return "Positive", score
            if r <= 2 and score < 0.35:
                return "Negative", score
        except (TypeError, ValueError):
            pass
    if score >= 0.15:
        label = "Positive"
    elif score <= -0.15:
        label = "Negative"
    else:
        label = "Neutral"
    return label, score

def detect_themes(text):
    lower = str(text).lower()
    found = []
    for theme, terms in THEMES.items():
        if any(re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", lower) for term in terms):
            found.append(theme)
    return found or ["General Experience"]

def make_response(row):
    name = str(row.get("name", "")).strip()
    greeting = f"Hello {name}, " if name and name.lower() not in ("nan", "none") else "Hello, "
    themes = row["Themes"]
    sentiment = row["Sentiment"]
    if sentiment == "Positive":
        theme = themes[0]
        body = POSITIVE.get(theme, "We’re delighted you had a positive experience. Thank you for sharing your feedback!")
    elif sentiment == "Negative":
        theme = themes[0]
        body = NEGATIVE.get(theme, "We’re sorry your experience did not meet expectations. Thank you for bringing this to our attention.")
    else:
        body = "Thank you for taking the time to share your feedback. We appreciate hearing from you and will use your comments to keep improving."
    return greeting + body + " We hope to welcome you again."

def analyse(df):
    df = df.copy()
    df["Review"] = df["Review"].fillna("").astype(str).str.strip()
    df = df[df["Review"] != ""].copy()
    if df.empty:
        return df
    ratings = df["Rating"] if "Rating" in df.columns else pd.Series([None] * len(df), index=df.index)
    results = [detect_sentiment(t, r) for t, r in zip(df["Review"], ratings)]
    df["Sentiment"] = [x[0] for x in results]
    df["Sentiment Score"] = [round(x[1], 3) for x in results]
    df["Themes"] = df["Review"].apply(detect_themes)
    df["Primary Theme"] = df["Themes"].apply(lambda x: x[0])
    df["Draft Response"] = df.apply(make_response, axis=1)
    if "Status" not in df.columns:
        df["Status"] = "Needs review"
    return df

def metric(label, value, note):
    st.markdown(f"""<div class="metric-card">
    <div class="metric-label">{label}</div><div class="metric-value">{value}</div>
    <div class="metric-note">{note}</div></div>""", unsafe_allow_html=True)

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## ✦ ReviewSense AI")
    st.caption("CUSTOMER FEEDBACK STUDIO")
    page = st.radio("WORKSPACE", ["Overview", "Review Explorer", "Response Approval", "Export & Guide"], label_visibility="visible")
    st.markdown("---")
    st.markdown("**Quick start**")
    st.caption("Upload a CSV of public reviews, or explore the included 100-review demo dataset.")
    if st.button("Load demo reviews", use_container_width=True):
        st.session_state["use_demo"] = True
        st.rerun()
    st.markdown("---")
    st.caption("AI-assisted analysis · Human-approved replies")

# ---------- Load data ----------
demo_path = "sample_data/sample_reviews.csv"
uploaded = st.session_state.get("uploaded_file")
if uploaded is None:
    uploaded = st.file_uploader("Upload your reviews CSV", type=["csv"], label_visibility="collapsed", key="main_uploader")
if uploaded is not None:
    try:
        raw = pd.read_csv(uploaded)
        st.session_state["raw_reviews"] = raw
        st.session_state["use_demo"] = False
    except Exception as e:
        st.error(f"Could not read this CSV: {e}")
if st.session_state.get("use_demo") or ("raw_reviews" not in st.session_state and uploaded is None):
    try:
        st.session_state["raw_reviews"] = pd.read_csv(demo_path)
    except FileNotFoundError:
        st.session_state["raw_reviews"] = pd.DataFrame({"Review": []})

raw_df = st.session_state.get("raw_reviews", pd.DataFrame())
if not raw_df.empty:
    # Normalise common column names.
    rename = {}
    for c in raw_df.columns:
        key = c.strip().lower()
        if key in ["review", "reviews", "text", "comment", "feedback"]:
            rename[c] = "Review"
        elif key in ["rating", "stars", "score"]:
            rename[c] = "Rating"
        elif key in ["name", "customer", "reviewer"]:
            rename[c] = "name"
        elif key in ["date", "review_date"]:
            rename[c] = "Date"
        elif key in ["source", "platform"]:
            rename[c] = "Source"
    raw_df = raw_df.rename(columns=rename)
    if "Review" not in raw_df.columns:
        st.error("Your CSV needs a review column. Accepted names include Review, Text, Comment or Feedback.")
        st.stop()
    if "Rating" not in raw_df.columns:
        raw_df["Rating"] = None
    if "name" not in raw_df.columns:
        raw_df["name"] = ""
    if "Date" not in raw_df.columns:
        raw_df["Date"] = ""
    if "Source" not in raw_df.columns:
        raw_df["Source"] = "Uploaded"
    if "review_state" not in st.session_state:
        st.session_state["review_state"] = {}
    data = analyse(raw_df)
    for idx, row in data.iterrows():
        saved = st.session_state["review_state"].get(str(idx))
        if saved:
            data.at[idx, "Status"] = saved.get("Status", data.at[idx, "Status"])
            data.at[idx, "Draft Response"] = saved.get("Draft Response", data.at[idx, "Draft Response"])
    st.session_state["analysed"] = data
else:
    data = pd.DataFrame()

# ---------- Header ----------
st.markdown("""
<div class="hero">
    <div style="font-size:.78rem;letter-spacing:2px;font-weight:700;color:#a9d9d5;">
        CUSTOMER EXPERIENCE INTELLIGENCE
    </div>
    <h1>ReviewSense</h1>
    <p>Understand feedback. Discover insights. Respond better.</p>
    <p>
        Turn customer feedback into action. Discover recurring themes,
        understand sentiment and prepare thoughtful responses,
        with a human in control.
    </p>
</div>
""", unsafe_allow_html=True)

if data.empty:
    st.info("Upload a CSV containing customer reviews, or select **Load demo reviews** in the sidebar to explore the project.")
    st.markdown("**Required column:** `Review`  ·  **Optional columns:** `Rating`, `Name`, `Date`, `Source`")
    st.stop()

# ---------- Pages ----------
if page == "Overview":
    st.markdown('<div class="section-title">Performance snapshot</div>', unsafe_allow_html=True)
    total = len(data)
    pos = int((data["Sentiment"] == "Positive").sum())
    neg = int((data["Sentiment"] == "Negative").sum())
    neutral = int((data["Sentiment"] == "Neutral").sum())
    approved = int((data["Status"] == "Approved").sum())
    c1,c2,c3,c4 = st.columns(4)
    with c1: metric("REVIEWS ANALYSED", f"{total:,}", "Customer feedback records")
    with c2: metric("POSITIVE", f"{pos/total:.0%}", f"{pos} reviews")
    with c3: metric("NEGATIVE", f"{neg/total:.0%}", f"{neg} reviews")
    with c4: metric("REPLIES APPROVED", f"{approved}", f"Out of {total} drafts")
    st.write("")
    left, right = st.columns([1,1])
    with left:
        st.markdown('<div class="section-title">Sentiment distribution</div>', unsafe_allow_html=True)
        counts = data["Sentiment"].value_counts().reindex(["Positive","Neutral","Negative"], fill_value=0).reset_index()
        counts.columns = ["Sentiment","Reviews"]
        fig = px.pie(counts, names="Sentiment", values="Reviews", hole=.62,
                     color="Sentiment", color_discrete_map={"Positive":"#269879","Neutral":"#e7ad4d","Negative":"#dc6b70"})
        fig.update_traces(textposition="inside", textinfo="percent", hole=.62)
        fig.update_layout(margin=dict(t=15,b=15,l=5,r=5), legend_title="", paper_bgcolor="rgba(0,0,0,0)", font_color="#334155")
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.markdown('<div class="section-title">Most-mentioned themes</div>', unsafe_allow_html=True)
        theme_counts = data.explode("Themes")["Themes"].value_counts().head(7).sort_values().reset_index()
        theme_counts.columns = ["Theme","Mentions"]
        fig = px.bar(theme_counts, x="Mentions", y="Theme", orientation="h", text="Mentions",
                     color="Mentions", color_continuous_scale=["#b8dcd6","#237b78"])
        fig.update_layout(margin=dict(t=15,b=15,l=5,r=5), coloraxis_showscale=False,
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", xaxis_title="Review mentions", yaxis_title="")
        st.plotly_chart(fig, use_container_width=True)
    st.markdown('<div class="section-title">What customers are telling you</div>', unsafe_allow_html=True)
    summary_cols = st.columns(3)
    theme_summary = data.explode("Themes").groupby(["Themes","Sentiment"]).size().unstack(fill_value=0)
    top_themes = data.explode("Themes")["Themes"].value_counts().head(3).index.tolist()
    for col, theme in zip(summary_cols, top_themes):
        with col:
            row = theme_summary.loc[theme] if theme in theme_summary.index else pd.Series(dtype=int)
            most = row.idxmax() if len(row) else "Mixed"
            st.markdown(f"""<div class="metric-card"><div class="metric-label">TOP THEME</div>
            <div style="font-size:1.05rem;font-weight:800;color:#172b42;margin:5px 0">{theme}</div>
            <div class="small-muted">Most common tone: <b>{most}</b></div></div>""", unsafe_allow_html=True)
    st.caption("Theme and sentiment labels are automated estimates. Review the original comments before making business decisions.")

elif page == "Review Explorer":
    st.markdown('<div class="section-title">Explore individual reviews</div>', unsafe_allow_html=True)
    f1,f2,f3 = st.columns(3)
    with f1: sentiment_filter = st.multiselect("Sentiment", ["Positive","Neutral","Negative"], default=["Positive","Neutral","Negative"])
    with f2: theme_options = sorted(set(t for themes in data["Themes"] for t in themes))
    with f2: theme_filter = st.multiselect("Theme", theme_options)
    with f3: search_text = st.text_input("Search review text", placeholder="e.g. waiting, breakfast...")
    filtered = data[data["Sentiment"].isin(sentiment_filter)]
    if theme_filter:
        filtered = filtered[filtered["Themes"].apply(lambda ts: any(t in ts for t in theme_filter))]
    if search_text:
        filtered = filtered[filtered["Review"].str.contains(search_text, case=False, na=False)]
    st.caption(f"Showing {len(filtered)} of {len(data)} reviews")
    show = filtered.copy()
    show["Themes"] = show["Themes"].apply(lambda x: ", ".join(x))
    st.dataframe(show[["Review","Rating","Sentiment","Themes","Draft Response","Status"]], use_container_width=True, hide_index=True)

elif page == "Response Approval":
    st.markdown('<div class="section-title">Response review queue</div>', unsafe_allow_html=True)
    st.caption("Edit each suggested reply, then approve or reject it. Nothing is posted automatically.")
    pending = data[data["Status"] != "Approved"]
    if pending.empty:
        st.success("All response drafts have been approved.")
    else:
        st.write(f"**{len(pending)}** responses awaiting a decision")
        selected = st.selectbox("Choose a review", pending.index.tolist(), format_func=lambda i: f"Review #{i+1} · {data.loc[i, 'Sentiment']} · {data.loc[i, 'Primary Theme']}")
        row = data.loc[selected]
        st.markdown(f"**Customer review**  ·  <span style='color:#8290a3'>{row['Sentiment']} sentiment</span>", unsafe_allow_html=True)
        st.info(row["Review"])
        edited = st.text_area("Suggested response (editable)", value=row["Draft Response"], height=150, key=f"response_{selected}")
        b1,b2,b3 = st.columns([1,1,2])
        with b1:
            if st.button("✓ Approve response", type="primary", use_container_width=True):
                st.session_state["review_state"][str(selected)] = {"Status":"Approved","Draft Response":edited}
                st.success("Response approved for human use.")
                st.rerun()
        with b2:
            if st.button("Reject draft", use_container_width=True):
                st.session_state["review_state"][str(selected)] = {"Status":"Rejected","Draft Response":edited}
                st.warning("Draft marked as rejected.")
                st.rerun()
        with b3:
            if st.button("Save edited draft", use_container_width=True):
                st.session_state["review_state"][str(selected)] = {"Status":"Needs review","Draft Response":edited}
                st.success("Your edit has been saved.")
                st.rerun()
        st.markdown("---")
        st.markdown("**Approval progress**")
        approved_count = int((data["Status"] == "Approved").sum())
        st.progress(approved_count / len(data))
        st.caption(f"{approved_count} of {len(data)} approved")

else:
    st.markdown('<div class="section-title">Export your analysis</div>', unsafe_allow_html=True)
    export_df = data.copy()
    export_df["Themes"] = export_df["Themes"].apply(lambda x: ", ".join(x))
    st.download_button("⬇ Download all analysed reviews (CSV)", export_df.to_csv(index=False).encode("utf-8"), "reviewsense_analysis.csv", "text/csv", use_container_width=True)
    approved_df = export_df[export_df["Status"] == "Approved"]
    st.download_button("⬇ Download approved response drafts (CSV)", approved_df[["Review","Sentiment","Themes","Draft Response","Status"]].to_csv(index=False).encode("utf-8"), "approved_responses.csv", "text/csv", use_container_width=True, disabled=approved_df.empty)
    st.markdown("---")
    st.markdown("### CSV format")
    st.code("Review,Rating,Name,Date,Source\nThe staff were friendly and the food was delicious,5,Alex,2026-11-01,Google", language="csv")
    st.markdown("### How the analysis works")
    st.markdown("""
    - **Sentiment:** VADER estimates the tone of each review. If a star rating is supplied, it is also considered.
    - **Themes:** Keyword-based matching groups comments into common hospitality topics.
    - **Response drafts:** Polite templates are selected based on the review's sentiment and main theme.
    - **Human approval:** A person edits and approves or rejects every draft before it is used.

    This starter project does not scrape review websites or publish replies. Upload reviews that you are permitted to use, and verify every automated label and response.
    """)
    st.warning("Automated sentiment and theme detection can make mistakes, especially with sarcasm, mixed feedback or unusual wording. Always check the original review.")
