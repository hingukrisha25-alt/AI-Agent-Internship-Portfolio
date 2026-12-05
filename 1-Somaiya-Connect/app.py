"""
app.py
The website of KJSIT Guideline, built with Streamlit.

Run it with:   python -m streamlit run app.py
"""

import base64
import html
from pathlib import Path

import streamlit as st

from chatbot import CollegeChatbot
from pdf_reader import list_pdfs, load_documents

BASE_DIR = Path(__file__).parent
DOCUMENTS_DIR = BASE_DIR / "documents"
LOGO_FILE = BASE_DIR / "assets" / "logo.png"      # optional: add your own logo here

SUGGESTIONS = [
    "What courses are offered?",
    "Where can I find examination information?",
    "What admission information is available?",
    "What facilities are available on campus?",
]

WELCOME = ("Hello! I'm SOMAIYA CONNECT. Ask me a question about the college. "
           "I answer only from the college PDF documents and show you the page.")

st.set_page_config(page_title="SOMAIYA CONNECTe", page_icon="🎓", layout="centered")

CSS = """
<style>
.block-container { max-width: 820px; padding-top: 3.5rem; padding-bottom: 3rem; }
.header { display:flex; align-items:center; gap:16px; padding:20px 22px; border-radius:18px;
          background:linear-gradient(120deg,#8f1d2c,#b8323f); color:#fff; margin-bottom:18px;
          box-shadow:0 8px 24px rgba(143,29,44,.18); }
.logo { width:64px; height:64px; flex:0 0 64px; border-radius:50%; background:#fff;
        color:#8f1d2c; display:flex; align-items:center; justify-content:center;
        font-weight:800; font-size:17px; overflow:hidden; }
.logo img { width:100%; height:100%; object-fit:contain; }
.college { font-size:.82rem; opacity:.9; letter-spacing:.02em; }
.title { font-size:1.7rem; font-weight:800; line-height:1.2; }
.subtitle { font-size:.98rem; opacity:.92; }
.row { display:flex; margin:10px 0; }
.row.student { justify-content:flex-end; }
.bubble { max-width:85%; padding:12px 16px; border-radius:18px; font-size:.95rem;
          line-height:1.55; overflow-wrap:anywhere; color:#1f2430; }
.student .bubble { background:#8f1d2c; color:#fff; border-bottom-right-radius:4px; }
.bot .bubble { background:#fff; border:1px solid #e8e3e4; border-bottom-left-radius:4px;
               box-shadow:0 2px 10px rgba(30,20,20,.05); }
.who { font-size:.72rem; font-weight:700; opacity:.7; margin-bottom:3px; }
.heading { font-weight:700; color:#8f1d2c; margin-top:6px; }
.passage { background:#faf7f7; border-left:3px solid #b8323f; border-radius:8px;
           padding:10px 12px; margin-top:8px; max-height:460px; overflow-y:auto; }
.passage div { margin-bottom:3px; }
.sources { margin-top:10px; display:flex; flex-wrap:wrap; gap:6px; align-items:center; }
.chip { background:#f3e9ea; color:#7a1825; border-radius:999px; padding:3px 10px;
        font-size:.76rem; font-weight:600; }
.label { font-size:.76rem; font-weight:700; color:#666; }
.stButton, .stButton button, .stFormSubmitButton, .stFormSubmitButton button { width:100%; }
@media (max-width:600px) {
  .block-container { padding-left:.8rem; padding-right:.8rem; }
  .header { padding:14px; gap:12px; }
  .logo { width:48px; height:48px; flex-basis:48px; font-size:14px; }
  .title { font-size:1.3rem; }
  .bubble { max-width:94%; }
}
</style>
"""


def logo_html():
    if LOGO_FILE.is_file():
        data = base64.b64encode(LOGO_FILE.read_bytes()).decode()
        return f'<img src="data:image/png;base64,{data}" alt="College logo">'
    return "KJSIT"      # placeholder until you add assets/logo.png


@st.cache_resource(show_spinner="Reading the college documents...")
def build_chatbot(file_signature):
    """Runs again only when a PDF is added, removed or changed."""
    chunks, loaded, warnings = load_documents(DOCUMENTS_DIR)
    return CollegeChatbot(chunks), loaded, warnings


def file_signature():
    return tuple((p.name, p.stat().st_size, p.stat().st_mtime) for p in list_pdfs(DOCUMENTS_DIR))


def student_bubble(text):
    return ('<div class="row student"><div class="bubble"><div class="who">You</div>'
            f"{html.escape(text)}</div></div>")


def bot_bubble(answer):
    """Builds the HTML for one chatbot reply. All text is escaped for safety."""
    parts = ['<div class="row bot"><div class="bubble"><div class="who">KJSIT Guideline</div>']
    for section in answer.sections:
        if section.heading:
            parts.append(f'<div class="heading">{html.escape(section.heading)}</div>')
        parts.append(f"<div>{html.escape(section.message).replace(chr(10), '<br>')}</div>")
        for passage in section.passages:
            lines = "".join(f"<div>{html.escape(line)}</div>" for line in passage.split("\n"))
            parts.append(f'<div class="passage">{lines}</div>')
        if section.sources:
            label = "Sources:" if section.found else "Related pages:"
            chips = "".join(f'<span class="chip">📄 {html.escape(name)} · page {page}</span>'
                            for name, page in section.sources)
            parts.append(f'<div class="sources"><span class="label">{label}</span>{chips}</div>')
    parts.append("</div></div>")
    return "".join(parts)


def add_question(bot, question):
    question = question.strip()
    if not question:
        return
    try:
        answer = bot.ask(question)
    except Exception as error:     # show a friendly message instead of crashing
        st.error(f"Something went wrong while searching: {error}")
        return
    st.session_state.history.append((question, answer))


def clear_chat():
    st.session_state.history = []


def main():
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        f'<div class="header"><div class="logo">{logo_html()}</div><div>'
        '<div class="college">K J Somaiya Institute of Technology</div>'
        '<div class="title">SOMAIYA CONNECT</div>'
        '<div class="subtitle">Your Smart Campus Assistant</div></div></div>',
        unsafe_allow_html=True)

    st.session_state.setdefault("history", [])
    bot, loaded, warnings = build_chatbot(file_signature())

    if not loaded:
        st.error("No readable PDF documents are loaded. Add PDF files to the "
                 "'documents' folder, then refresh this page.")
    for warning in warnings:
        st.warning(warning)

    with st.expander(f"📚 Documents loaded: {len(loaded)}"):
        for name in loaded:
            st.text(name)
        st.caption("Answers are copied from these files. Please confirm important "
                   "details with the college office.")

    st.markdown("**Suggested questions**")
    columns = st.columns(2)
    for number, suggestion in enumerate(SUGGESTIONS):
        if columns[number % 2].button(suggestion, key=f"suggest{number}"):
            add_question(bot, suggestion)

    # The chat is drawn in this box, which sits above the input field.
    chat_area = st.container()

    with st.form("ask_form", clear_on_submit=True):
        text_column, button_column = st.columns([5, 1])
        question = text_column.text_input("Your question", label_visibility="collapsed",
                                          placeholder="Type your question about KJSIT...",
                                          max_chars=500)
        sent = button_column.form_submit_button("Send", type="primary")
    if sent:
        add_question(bot, question)

    st.button("🗑️ Clear Chat", on_click=clear_chat)

    with chat_area:
        st.markdown(f'<div class="row bot"><div class="bubble"><div class="who">SOMAIYA CONNECT'
                    f"</div>{WELCOME}</div></div>", unsafe_allow_html=True)
        for asked, answer in st.session_state.history:
            st.markdown(student_bubble(asked), unsafe_allow_html=True)
            st.markdown(bot_bubble(answer), unsafe_allow_html=True)


main()
