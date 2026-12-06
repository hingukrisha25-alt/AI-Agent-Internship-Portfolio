"""theme.py - the Botanical Editorial look (no blue anywhere).

Palette
    Warm Ivory   #F5F3E9   page background
    Forest Green #344E41   primary
    Sage Green   #A3B18A   secondary
    Terracotta   #C97855   accent
    Soft White   #FFFEFA   cards
    Charcoal     #292D29   text
"""
import html

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Inter:wght@400;500;600&display=swap');

:root {
  --ivory:#F5F3E9; --forest:#344E41; --sage:#A3B18A; --terra:#C97855;
  --card:#FFFEFA; --text:#292D29; --muted:#5C6B5F; --line:#DAD7C3;
}

.stApp { background: var(--ivory); color: var(--text);
         font-family: 'Inter','Segoe UI',system-ui,sans-serif; }
.block-container { max-width: 1080px; padding-top: 2rem; padding-bottom: 4rem; }
footer { visibility: hidden; }

h1, h2, h3, h4 { font-family: 'Playfair Display', Georgia, serif; color: var(--forest);
                 letter-spacing: -0.01em; }
a { color: var(--terra); }
a:hover { color: var(--forest); }

/* ---------- hero ---------- */
.mi-hero { background: linear-gradient(135deg, #344E41 0%, #3F5C4C 100%);
  border-radius: 22px; padding: 2.4rem 2.6rem; margin-bottom: 1.2rem; position: relative;
  overflow: hidden; box-shadow: 0 14px 36px rgba(52,78,65,.18); }
.mi-hero::after { content:""; position:absolute; right:-60px; top:-60px; width:240px; height:240px;
  border-radius:50%; background: rgba(163,177,138,.18); }
.mi-eyebrow { color: var(--terra); font-size:.78rem; font-weight:600; letter-spacing:.18em;
  text-transform: uppercase; }
.mi-hero h1 { color: var(--ivory); font-size: 2.7rem; margin: .35rem 0 .4rem; padding: 0; line-height:1.1; }
.mi-tagline { color: #DDE5D0; font-size: 1.12rem; font-style: italic; margin: 0; }
.mi-leaf { position:absolute; right:34px; bottom:14px; opacity:.9; }

/* ---------- step cards ---------- */
.mi-steps { display:grid; grid-template-columns: repeat(4, 1fr); gap: .8rem; margin: 0 0 1.2rem; }
.mi-step { background: var(--card); border:1px solid var(--line); border-radius:14px;
  padding: .85rem 1rem; }
.mi-step b { color: var(--forest); display:block; font-size:.9rem; }
.mi-step span { color: var(--muted); font-size:.8rem; }
.mi-num { display:inline-block; width:1.5rem; height:1.5rem; line-height:1.5rem; text-align:center;
  border-radius:50%; background: var(--terra); color:#fff; font-size:.78rem; font-weight:600;
  margin-bottom:.3rem; }

/* ---------- callouts ---------- */
.mi-callout { border-radius: 12px; padding: .8rem 1rem; margin: .6rem 0; font-size: .92rem;
  border-left: 5px solid var(--forest); background: #EDEEE4; color: var(--text); }
.mi-callout b { color: var(--forest); }
.mi-warn { border-left-color: var(--terra); background: #FBEFE8; }
.mi-warn b { color: #A4552F; }
.mi-ok { border-left-color: var(--sage); background: #EEF2E6; }

/* ---------- metric cards ---------- */
.mi-cards { display:grid; grid-template-columns: repeat(3, 1fr); gap:.8rem; margin:.4rem 0 1rem; }
.mi-card { background: var(--card); border:1px solid var(--line); border-radius:14px; padding:1rem 1.2rem; }
.mi-card .n { font-family:'Playfair Display',Georgia,serif; font-size:2rem; color:var(--forest); line-height:1; }
.mi-card .l { color: var(--muted); font-size:.82rem; margin-top:.3rem; }
.mi-card.bad .n { color: var(--terra); }

/* ---------- tabs = cards ---------- */
.stTabs [data-baseweb="tab-list"] { gap: .4rem; border-bottom: 1px solid var(--line); }
.stTabs [data-baseweb="tab"] { font-weight: 600; color: var(--muted); }
.stTabs [aria-selected="true"] { color: var(--forest); }
.stTabs [data-baseweb="tab-highlight"] { background-color: var(--terra); }
.stTabs [data-baseweb="tab-panel"] { background: var(--card); border:1px solid var(--line);
  border-top: none; border-radius: 0 0 18px 18px; padding: 1.6rem 1.8rem 1.8rem; }

/* ---------- inputs ---------- */
[data-testid="stWidgetLabel"] p { color: var(--forest); font-weight: 600; font-size:.9rem; }
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="base-input"] {
  background: #FBFAF3 !important; border-radius: 10px !important; }
[data-baseweb="input"], [data-baseweb="textarea"] { border: 1px solid var(--sage) !important; }
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within {
  border-color: var(--terra) !important; box-shadow: 0 0 0 1px var(--terra) !important; }
[data-testid="stForm"] { background: #FBFAF3; border: 1px solid var(--line); border-radius: 16px; }

/* ---------- buttons ---------- */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button,
[data-testid^="stBaseButton"] {
  background: var(--forest); color: var(--ivory); border: 1px solid var(--forest);
  border-radius: 10px; font-weight: 600; padding: .5rem 1.1rem; }
.stButton > button:hover, .stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover, [data-testid^="stBaseButton"]:hover {
  background: var(--terra); border-color: var(--terra); color: #fff; }
.stButton > button:disabled, .stDownloadButton > button:disabled, [data-testid^="stBaseButton"]:disabled {
  background: #B9C2B0; border-color: #B9C2B0; color: #F5F3E9; opacity: .8; }
.stButton > button p, .stDownloadButton > button p, [data-testid^="stBaseButton"] p { color: inherit; }

/* ---------- report preview ---------- */
.brief { background: var(--card); border: 1px solid var(--line); border-top: 8px solid var(--forest);
  border-radius: 6px; padding: 2rem 2.3rem; box-shadow: 0 10px 34px rgba(52,78,65,.12);
  font-size: .93rem; line-height: 1.55; color: var(--text); }
.brief-eyebrow { font-size:.72rem; letter-spacing:.15em; text-transform:uppercase;
  color: var(--terra); font-weight:600; }
.brief-title { font-family:'Playfair Display',Georgia,serif; font-size:1.95rem; color:var(--forest);
  margin:.25rem 0 .35rem; line-height:1.2; font-weight:700; }
.brief-obj { font-style: italic; }
.brief-meta { color: var(--muted); font-size:.8rem; margin-top:.2rem; }
.brief-notice { background:#F3E0D3; border-left:4px solid var(--terra); padding:.55rem .8rem;
  margin:.8rem 0 .2rem; font-weight:600; font-size:.82rem; border-radius:4px; }
.brief-h { font-size:.74rem; letter-spacing:.15em; text-transform:uppercase; color:var(--forest);
  font-weight:700; border-bottom:1px solid var(--sage); padding-bottom:.25rem; margin:1.3rem 0 .6rem; }
.brief-p { margin:.2rem 0 .5rem; }
.brief-empty { color: var(--muted); font-style: italic; margin:.2rem 0; }
.brief-ul { margin:.2rem 0 .3rem; padding-left:1.2rem; }
.brief-ul li::marker { color: var(--terra); }
.brief-table { width:100%; border-collapse:collapse; font-size:.88rem; }
.brief-table th { background: var(--forest); color: var(--ivory); text-align:left; padding:.45rem .6rem;
  font-size:.74rem; letter-spacing:.08em; text-transform:uppercase; }
.brief-table td { padding:.45rem .6rem; border-bottom:1px solid var(--line); vertical-align:top; }
.brief-table tr:nth-child(even) td { background:#F7F5EA; }
.brief-two { display:grid; grid-template-columns: 1fr 1fr; gap:1.2rem; }
.brief-sub { color: var(--terra); font-weight:700; font-size:.78rem; letter-spacing:.1em;
  text-transform:uppercase; margin-bottom:.1rem; }
.brief-ref { font-size:.84rem; margin:.25rem 0; word-break: break-word; }
.brief-muted { color: var(--muted); }
.brief-note { color: var(--muted); font-style: italic; font-size:.76rem; margin-top:.9rem; }
a.cite { font-weight:700; font-size:.82em; text-decoration:none; color: var(--terra); }

@media (max-width: 760px) {
  .mi-steps, .mi-cards, .brief-two { grid-template-columns: 1fr; }
  .mi-hero h1 { font-size: 2rem; }
}
</style>
"""

HERO = """
<div class="mi-hero">
  <div class="mi-eyebrow">Market Insights</div>
  <h1>Research Brief Generator</h1>
  <p class="mi-tagline">Turn research into insights. Make every finding count.</p>
  <svg class="mi-leaf" width="110" height="80" viewBox="0 0 110 80" fill="none" aria-hidden="true">
    <path d="M6 74 C 30 60, 60 44, 100 8" stroke="#A3B18A" stroke-width="2.5" stroke-linecap="round"/>
    <ellipse cx="34" cy="48" rx="15" ry="7" transform="rotate(-38 34 48)" fill="#A3B18A"/>
    <ellipse cx="58" cy="32" rx="15" ry="7" transform="rotate(-38 58 32)" fill="#C97855"/>
    <ellipse cx="82" cy="17" rx="13" ry="6" transform="rotate(-38 82 17)" fill="#A3B18A"/>
    <ellipse cx="44" cy="62" rx="12" ry="5.5" transform="rotate(12 44 62)" fill="#DDE5D0"/>
  </svg>
</div>
<div class="mi-steps">
  <div class="mi-step"><div class="mi-num">1</div><b>Topic &amp; summary</b><span>Say what you are researching</span></div>
  <div class="mi-step"><div class="mi-num">2</div><b>Key findings</b><span>Trends, opportunities, challenges</span></div>
  <div class="mi-step"><div class="mi-num">3</div><b>Statistics</b><span>Every figure needs a source</span></div>
  <div class="mi-step"><div class="mi-num">4</div><b>Brief</b><span>Preview, then download PDF / TXT</span></div>
</div>
"""


def flat(markup: str) -> str:
    """Remove line breaks and indentation so Streamlit never mistakes HTML for a code block."""
    return "".join(line.strip() for line in markup.splitlines())


def callout(kind: str, message_html: str) -> str:
    """A coloured notice box. kind is 'warn', 'ok' or 'note'.

    message_html may contain simple tags such as <b>. Escape user text with
    html.escape() before putting it in.
    """
    css = {"warn": "mi-warn", "ok": "mi-ok", "note": ""}.get(kind, "")
    return f'<div class="mi-callout {css}">{message_html}</div>'


def esc(text: str) -> str:
    """Escape user text for use inside callout()."""
    return html.escape(str(text)).replace("$", "&#36;")
