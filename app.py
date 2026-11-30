import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from core.database import initialize_database
from core.llm import generate_sql
from core.schema import get_schema
from core.sql_validator import execute_read_only

load_dotenv()

DB_PATH = Path(__file__).with_name("querypilot.db")
EXAMPLES = [
    "List all employees with their department names.",
    "Which projects are currently active, and who manages them?",
    "Show the number of employees in each department.",
    "Which employees are assigned to more than one project?",
]

st.set_page_config(page_title="QueryPilot", page_icon="⌘", layout="wide")
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp { background: #0b1020; color: #e8edf7; }
    [data-testid="stHeader"] { background: rgba(11,16,32,0); }
    [data-testid="stSidebar"] { background: #10182b; border-right: 1px solid #26324a; }
    .hero { padding: 1.1rem 0 1.3rem; }
    .eyebrow { color: #7c9cff; font: 500 0.78rem 'DM Mono', monospace; letter-spacing: .12em; text-transform: uppercase; }
    .hero h1 { color: #f4f7ff; font-size: 2.55rem; letter-spacing: -.055em; margin: .25rem 0 0; }
    .hero p { color: #9eacc4; font-size: 1.02rem; margin-top: .35rem; }
    .muted { color: #93a3bd; font-size: .88rem; }
    .stTextArea textarea { background: #111a2e !important; border: 1px solid #344563 !important; color: #f4f7ff !important; border-radius: 10px !important; }
    .stButton button[kind="primary"] { background: #6d8cff; border: 0; color: #081126; font-weight: 700; border-radius: 9px; }
    .stButton button { border-radius: 9px; }
    code, pre { font-family: 'DM Mono', monospace !important; }
    [data-testid="stDataFrame"] { border: 1px solid #263550; border-radius: 10px; overflow: hidden; }
    hr { border-color: #263550; }
    h2, h3 { color: #eaf0ff; }
</style>
""", unsafe_allow_html=True)


initialize_database(DB_PATH)

st.markdown("""
<div class="hero">
  <div class="eyebrow">Your database, in plain English</div>
  <h1>⌘ QueryPilot</h1>
  <p>Ask questions. Get SQL. Explore data.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### QueryPilot")
    st.markdown(
        '<p class="muted">A lightweight natural-language interface for your data.</p>',
        unsafe_allow_html=True,
    )
    st.divider()
    st.markdown("**Sample database**")
    st.caption("SQLite · 3 tables · read-only queries")
    st.markdown("**Tables**")
    st.code("employees\ndepartments\nprojects", language="text")
    st.divider()
    st.markdown("**Try asking**")
    for index, example in enumerate(EXAMPLES):
        if st.button(example, key=f"example_{index}", use_container_width=True):
            st.session_state.question = example

schema = get_schema(DB_PATH)
st.markdown("### What would you like to know?")
question = st.text_area(
    "Ask a question about your data",
    key="question",
    placeholder="e.g. Which department has the highest average salary?",
    height=105,
    label_visibility="collapsed",
)

generate_col, hint_col = st.columns([1, 5])
with generate_col:
    generate_clicked = st.button("Generate SQL  →", type="primary", use_container_width=True)
with hint_col:
    st.markdown(
        '<p class="muted" style="padding-top:.55rem">Your question is translated using the live database schema.</p>',
        unsafe_allow_html=True,
    )

if generate_clicked:
    if not question.strip():
        st.warning("Enter a question first.")
    else:
        with st.spinner("Reading schema and generating SQL…"):
            try:
                sql, explanation = generate_sql(question.strip(), schema)
                st.session_state.generated_sql = sql
                st.session_state.explanation = explanation
                st.session_state.generated_for = question.strip()
                st.session_state.query_result = None
                st.session_state.query_error = None
            except ValueError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(
                    "Could not generate SQL. Check your API key, model and endpoint, "
                    f"then try again. Details: {exc}"
                )

if st.session_state.get("generated_sql"):
    st.divider()
    st.markdown("### Generated query")
    st.code(st.session_state.generated_sql, language="sql")
    if st.session_state.get("explanation"):
        st.markdown("**Query explanation**")
        st.write(st.session_state.explanation)

    if st.button("▶  Execute query", type="primary"):
        try:
            with st.spinner("Running read-only query…"):
                st.session_state.query_result = execute_read_only(
                    st.session_state.generated_sql, DB_PATH
                )
            st.session_state.query_error = None
        except ValueError as exc:
            st.session_state.query_error = str(exc)
            st.session_state.query_result = None
        except Exception as exc:
            st.session_state.query_error = f"Unexpected execution error: {exc}"
            st.session_state.query_result = None

if st.session_state.get("query_error"):
    st.error(st.session_state.query_error)

if st.session_state.get("query_result") is not None:
    result = st.session_state.query_result
    st.markdown("### Results")
    st.caption(f"{len(result):,} row(s) returned")
    st.dataframe(result, use_container_width=True, hide_index=True)
