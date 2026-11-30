import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from core.database import (
    delete_query,
    initialize_database,
    list_queries,
    record_query,
    set_query_saved,
)
from core.llm import correct_sql, generate_sql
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
MAX_CORRECTION_ATTEMPTS = 2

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
schema = get_schema(DB_PATH)

if "active_query_id" not in st.session_state:
    st.session_state.active_query_id = None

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

    st.divider()
    st.markdown("**Saved queries**")
    saved_queries = list_queries(DB_PATH, saved_only=True)
    if saved_queries:
        saved_labels = {
            f"{item['question'][:42]} · #{item['id']}": item for item in saved_queries
        }
        selected_saved = st.selectbox("Saved", list(saved_labels), label_visibility="collapsed")
        if st.button("Load saved query", use_container_width=True):
            item = saved_labels[selected_saved]
            st.session_state.question = item["question"]
            st.session_state.generated_sql = item["sql"]
            st.session_state.explanation = item["explanation"] or ""
            st.session_state.generated_for = item["question"]
            st.session_state.active_query_id = item["id"]
            st.session_state.validation_error = None
            st.session_state.query_result = None
            st.rerun()
    else:
        st.caption("Your saved queries will appear here.")

    st.markdown("**Recent history**")
    history = list_queries(DB_PATH, limit=10)
    if history:
        history_labels = {
            f"{item['question'][:38]} · #{item['id']}": item for item in history
        }
        selected_history = st.selectbox(
            "Recent", list(history_labels), key="history_select",
            label_visibility="collapsed",
        )
        history_col, delete_col = st.columns(2)
        with history_col:
            if st.button("Load", use_container_width=True):
                item = history_labels[selected_history]
                st.session_state.question = item["question"]
                st.session_state.generated_sql = item["sql"]
                st.session_state.explanation = item["explanation"] or ""
                st.session_state.generated_for = item["question"]
                st.session_state.active_query_id = item["id"]
                st.session_state.validation_error = (
                    item["status"] if item["status"] != "ready" else None
                )
                st.session_state.query_result = None
                st.rerun()
        with delete_col:
            if st.button("Delete", use_container_width=True):
                delete_query(DB_PATH, history_labels[selected_history]["id"])
                st.rerun()
    else:
        st.caption("No query history yet.")

st.markdown("""
<div class="hero">
  <div class="eyebrow">Your database, in plain English</div>
  <h1>⌘ QueryPilot</h1>
  <p>Ask questions. Get SQL. Explore data.</p>
</div>
""", unsafe_allow_html=True)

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
        with st.spinner("Generating and checking SQL…"):
            try:
                sql, explanation = generate_sql(question.strip(), schema)
                correction_count = 0
                validation_error = None

                while True:
                    try:
                        # A dry run catches syntax and schema errors before the user executes.
                        execute_read_only(sql, DB_PATH)
                        validation_error = None
                        break
                    except ValueError as exc:
                        validation_error = str(exc)
                        # Never ask the model to bypass a read-only/security rejection.
                        if "read-only" in validation_error.lower() or "only a single select" in validation_error.lower():
                            break
                        if correction_count >= MAX_CORRECTION_ATTEMPTS:
                            break
                        correction_count += 1
                        sql, explanation = correct_sql(
                            question.strip(), schema, sql, validation_error
                        )

                status = "ready" if validation_error is None else validation_error
                query_id = record_query(
                    DB_PATH, question.strip(), sql, explanation, status
                )
                st.session_state.generated_sql = sql
                st.session_state.explanation = explanation
                st.session_state.generated_for = question.strip()
                st.session_state.active_query_id = query_id
                st.session_state.validation_error = validation_error
                st.session_state.query_result = None
                st.session_state.query_error = None
                st.session_state.correction_count = correction_count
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
    if st.session_state.get("correction_count", 0):
        st.success(
            f"SQL automatically corrected and validated "
            f"({st.session_state.correction_count} correction attempt(s))."
        )
    if st.session_state.get("validation_error"):
        st.warning(
            "The query could not be validated after up to two correction attempts. "
            "Review the SQL before using it. " + st.session_state.validation_error
        )
    else:
        st.caption("Query passed SQLite validation.")
    st.code(st.session_state.generated_sql, language="sql")
    if st.session_state.get("explanation"):
        st.markdown("**Query explanation**")
        st.write(st.session_state.explanation)

    active_id = st.session_state.get("active_query_id")
    current_saved = any(
        item["id"] == active_id for item in list_queries(DB_PATH, saved_only=True)
    ) if active_id else False
    save_col, execute_col = st.columns([1, 5])
    with save_col:
        if active_id and st.button(
            "★ Saved" if current_saved else "☆ Save query",
            use_container_width=True,
        ):
            set_query_saved(DB_PATH, active_id, not current_saved)
            st.rerun()
    with execute_col:
        can_execute = not st.session_state.get("validation_error")
        if st.button("▶  Execute query", type="primary", disabled=not can_execute):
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
